from __future__ import annotations

import atexit
import os
import signal
import socket
import sys
import threading
import time
import uuid
from typing import Any

# Add parent directory to path when running as script
if __name__ == "__main__":
    parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if parent_dir not in sys.path:
        sys.path.insert(0, parent_dir)


def get_local_ip() -> str:
    """
    Get the local IP address of this machine.
    Returns the first non-loopback IPv4 address.
    """
    try:
        # Connect to a remote address to determine local IP
        # (doesn't actually send data)
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0)
        try:
            # Connect to a non-routable address (doesn't actually connect)
            s.connect(('10.254.254.254', 1))
            ip = s.getsockname()[0]
        except Exception:
            ip = '127.0.0.1'
        finally:
            s.close()
        return ip
    except Exception:
        return '127.0.0.1'

from dotenv import load_dotenv
from flask import (
    Flask,
    abort,
    jsonify,
    redirect,
    Response,
    render_template,
    request,
    send_file,
    url_for,
)

from photobooth.config import load_config
from photobooth.models.session import LeadData
from photobooth.pipeline.render import apply_filter, bgr_to_pil, composite_layout, save_jpg
from photobooth.services.camera import Camera, list_available_cameras
from photobooth.services.marketing import MarketingIntegrations
from photobooth.services.qr import QRService
from photobooth.services.queue import Job, OfflineQueue
from photobooth.services.session_store import SessionStore
from photobooth.services.storage import Storage
from photobooth.utils.fs import ensure_dir


def create_app() -> Flask:
    load_dotenv(override=False)
    cfg = load_config()

    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.secret_key = cfg.secret_key

    storage = Storage(cfg.data_dir)
    sessions = SessionStore(storage)
    queue = OfflineQueue(storage.jobs_path, storage.queue_state_path)
    qr = QRService()
    marketing = MarketingIntegrations()
    
    # Use mock camera if MOCK_CAMERA env var is set (for cloud deployment)
    use_mock_camera = os.getenv("MOCK_CAMERA", "0") == "1"
    if use_mock_camera:
        from photobooth.services.camera_mock import MockCamera
        camera = MockCamera(cfg.camera_index, cfg.camera_width, cfg.camera_height)
        print("[Camera] Using Mock Camera (Cloud Mode)")
    else:
        camera = Camera(cfg.camera_index, cfg.camera_width, cfg.camera_height)
        print("[Camera] Using Real Camera")
    # Don't start preview immediately - start only when needed
    # camera.start_preview(fps=15, jpeg_quality=70, max_width=960)

    ensure_dir(cfg.assets_dir)

    # Cleanup camera on app shutdown
    def cleanup_camera():
        try:
            camera.close()
        except Exception:
            pass

    atexit.register(cleanup_camera)
    
    # Also cleanup on signal (Ctrl+C, etc.)
    def signal_handler(sig, frame):
        cleanup_camera()
        os._exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    def job_handlers() -> dict[str, Any]:
        def _cloud_upload(job: Job) -> None:
            # Stub integration: will fail unless user implements
            session_id = job.payload["session_id"]
            file_path = job.payload["file_path"]
            _ = marketing.cloud_upload(file_path=file_path, meta={"session_id": session_id})

        def _send_email(job: Job) -> None:
            to_email = job.payload["to_email"]
            subject = job.payload["subject"]
            body = job.payload["body"]
            attachment_path = job.payload["attachment_path"]
            marketing.send_email(to_email, subject, body, attachment_path)

        def _crm_sync(job: Job) -> None:
            marketing.crm_sync(job.payload["lead"], job.payload.get("session_meta") or {})

        return {
            "cloud_upload": _cloud_upload,
            "send_email": _send_email,
            "crm_sync": _crm_sync,
        }

    def queue_worker() -> None:
        while True:
            try:
                queue.tick(handlers=job_handlers(), max_jobs=3)
            except Exception:
                # don't crash thread in prototype
                pass
            time.sleep(cfg.queue_tick_seconds)

    t = threading.Thread(target=queue_worker, daemon=True)
    t.start()

    @app.get("/")
    def home():
        return redirect(url_for("kiosk"))

    # ----------------------
    # Kiosk flow (minimal)
    # ----------------------
    @app.get("/kiosk")
    def kiosk():
        return render_template("kiosk_idle.html")

    @app.post("/kiosk/start")
    def kiosk_start():
        s = sessions.create()
        s.status = "new"
        sessions.save(s)
        return redirect(url_for("kiosk_config", session_id=s.session_id))

    @app.get("/kiosk/<session_id>/burst")
    def kiosk_burst(session_id: str):
        s = sessions.load(session_id)
        # Start preview only when entering burst page (lazy start)
        # Higher FPS for smoother preview (24-30 FPS)
        try:
            camera.start_preview(fps=30, jpeg_quality=75, max_width=960)
        except Exception:
            pass
        st = camera.status()
        # Get available cameras
        try:
            cameras = list_available_cameras(max_check=10)
        except Exception:
            cameras = []
        return render_template("kiosk_burst.html", session=s, camera_status=st, cameras=cameras, current_camera_index=cfg.camera_index)

    @app.get("/kiosk/<session_id>/live.jpg")
    def kiosk_live_jpg(session_id: str):
        # live view for burst page
        _ = session_id
        # Ensure preview is running
        try:
            camera.start_preview(fps=30, jpeg_quality=75, max_width=960)
        except Exception:
            pass
        data = camera.get_preview_jpeg()
        if not data:
            return Response(status=204)
        return Response(data, mimetype="image/jpeg", headers={"Cache-Control": "no-store"})

    @app.get("/kiosk/<session_id>/lead")
    def kiosk_lead(session_id: str):
        s = sessions.load(session_id)
        return render_template("kiosk_lead.html", session=s)

    @app.post("/kiosk/<session_id>/lead")
    def kiosk_lead_post(session_id: str):
        s = sessions.load(session_id)
        s.lead = LeadData(
            name=request.form.get("name", "").strip(),
            email=request.form.get("email", "").strip(),
            phone=request.form.get("phone", "").strip(),
            consent=request.form.get("consent", "") == "on",
        )
        sessions.save(s)
        return redirect(url_for("kiosk_share", session_id=session_id))

    @app.post("/api/kiosk/<session_id>/record_video")
    def api_record_video(session_id: str):
        """
        Record video frames for 5 seconds (for GIF).
        Returns list of frame paths.
        Each capture will have unique video frame files to avoid overwriting.
        """
        try:
            s = sessions.load(session_id)
            paths = storage.session_paths(session_id)
            from PIL import Image, ImageOps
            import time

            frames = []
            duration = 5.0  # 5 seconds
            fps = 12  # 12 frames per second for smoother motion
            frame_interval = 1.0 / fps
            start_time = time.time()
            
            # Tạo unique prefix để tránh ghi đè video frames của các capture khác
            # Dùng số lượng captures hiện tại + timestamp để đảm bảo unique
            capture_idx = len(s.captures) + 1
            timestamp = int(time.time() * 1000) % 100000  # Last 5 digits of timestamp
            frame_prefix = f"video_{capture_idx:02d}_{timestamp}"

            while time.time() - start_time < duration:
                frame_bgr = camera.capture_bgr()
                img = bgr_to_pil(frame_bgr)
                # Resize for GIF (640x480 for consistent size)
                img = ImageOps.fit(img, (640, 480), method=Image.Resampling.LANCZOS)
                
                idx = len(frames) + 1
                frame_name = f"{frame_prefix}_frame_{idx:03d}.jpg"
                frame_path = os.path.join(paths.captures_dir, frame_name)
                save_jpg(img, frame_path, quality=75)
                rel_frame = os.path.relpath(frame_path, paths.session_dir).replace("\\", "/")
                frames.append(rel_frame)
                
                time.sleep(frame_interval)

            print(f"[Record Video] Recorded {len(frames)} frames with prefix {frame_prefix}")
            return jsonify({"ok": True, "frames": frames})
        except Exception as e:
            return jsonify({"ok": False, "error": f"{type(e).__name__}: {e}"}), 500

    @app.post("/api/kiosk/<session_id>/capture_one")
    def api_capture_one(session_id: str):
        """
        Capture one photo and store it as raw (no filter).
        Also generate a thumbnail for selection UI.
        Expects 'video_frames' in POST body (list of frame paths from 5s recording).
        """
        try:
            s = sessions.load(session_id)
            paths = storage.session_paths(session_id)

            frame = camera.capture_bgr()
            img = bgr_to_pil(frame)
            # Giữ nguyên kích thước gốc, không resize
            idx = len(s.captures) + 1
            cap_name = f"cap_{idx:02d}.jpg"
            cap_path = os.path.join(paths.captures_dir, cap_name)
            # Tăng quality lên 100 (maximum) để có chất lượng cao nhất
            save_jpg(img, cap_path, quality=100)
            rel_cap = os.path.relpath(cap_path, paths.session_dir).replace("\\", "/")
            s.captures.append(rel_cap)

            # Store video frames for this capture (from 5s recording)
            video_frames_json = request.form.get("video_frames", "[]")
            import json
            try:
                video_frames_list = json.loads(video_frames_json)
                s.video_frames[rel_cap] = video_frames_list
                print(f"[Capture] Saved {len(video_frames_list)} video frames for {rel_cap}")
            except Exception as e:
                print(f"[Capture] Error saving video frames: {e}")
                pass

            # thumbnail
            from PIL import Image, ImageOps

            thumb = ImageOps.fit(img, (320, 240), method=Image.Resampling.LANCZOS)
            thumb_name = f"thumb_{idx:02d}.jpg"
            thumb_path = os.path.join(paths.renders_dir, thumb_name)
            save_jpg(thumb, thumb_path, quality=80)
            rel_thumb = os.path.relpath(thumb_path, paths.session_dir).replace("\\", "/")

            sessions.save(s)
            return jsonify(
                {
                    "ok": True,
                    "count": len(s.captures),
                    "target": s.capture_target,
                    "capture_relpath": rel_cap,
                    "thumb_relpath": rel_thumb,
                }
            )
        except Exception as e:
            return jsonify({"ok": False, "error": f"{type(e).__name__}: {e}"}), 500

    @app.get("/kiosk/<session_id>/select")
    def kiosk_select(session_id: str):
        s = sessions.load(session_id)
        paths = storage.session_paths(session_id)
        thumbs = []
        for i, rel in enumerate(s.captures, start=1):
            thumb_rel = f"renders/thumb_{i:02d}.jpg"
            thumbs.append({"cap": rel, "thumb": thumb_rel, "i": i})
        return render_template("kiosk_select.html", session=s, thumbs=thumbs)

    @app.post("/kiosk/<session_id>/select")
    def kiosk_select_post(session_id: str):
        s = sessions.load(session_id)
        selected = request.form.getlist("selected")
        # sanitize: keep only items that exist in captures
        selected = [x for x in selected if x in s.captures]
        s.selected = selected
        sessions.save(s)
        return redirect(url_for("kiosk_style", session_id=session_id))

    @app.get("/kiosk/<session_id>/config")
    def kiosk_config(session_id: str):
        s = sessions.load(session_id)
        return render_template("kiosk_config.html", session=s)

    @app.post("/kiosk/<session_id>/config")
    def kiosk_config_post(session_id: str):
        s = sessions.load(session_id)
        s.layout_id = request.form.get("layout_id", s.layout_id) or "4"
        # Reset state for new session flow
        s.export_file = ""
        s.export_gif = ""
        s.captures = []
        s.selected = []
        s.status = "capturing"
        sessions.save(s)
        return redirect(url_for("kiosk_burst", session_id=session_id))

    @app.get("/kiosk/<session_id>/style")
    def kiosk_style(session_id: str):
        s = sessions.load(session_id)
        return render_template("kiosk_style.html", session=s)

    @app.get("/api/kiosk/<session_id>/preview")
    def api_preview(session_id: str):
        """Render preview JPG from current style config (doesn't save file)"""
        s = sessions.load(session_id)
        paths = storage.session_paths(session_id)
        from PIL import Image
        from io import BytesIO

        # Get style from query params (for real-time preview) or session state
        filter_id = request.args.get("filter_id", s.filter_id or "none")
        background_id = request.args.get("background_id", s.background_id or "none")
        layout_id = request.args.get("layout_id", s.layout_id or "4")

        # Ensure we have selected photos
        need = int(layout_id or "4")
        rels = s.selected or s.captures[:need]
        if len(rels) < need:
            return jsonify({"error": "Not enough selected photos"}), 400

        photos = []
        for rel in rels[:need]:
            abs_p = os.path.join(paths.session_dir, rel)
            img = Image.open(abs_p).convert("RGB")
            img = apply_filter(img, filter_id)
            photos.append(img)

        overlay_path = None
        final_img = composite_layout(photos, layout_id, overlay_path=overlay_path)
        
        # Resize for preview (smaller, faster)
        preview_size = (620, 900)  # half size
        final_img.thumbnail(preview_size, Image.Resampling.LANCZOS)
        
        # Return as JPEG bytes
        buf = BytesIO()
        final_img.save(buf, format="JPEG", quality=85, optimize=True)
        buf.seek(0)
        return Response(buf.getvalue(), mimetype="image/jpeg")

    @app.post("/kiosk/<session_id>/style")
    def kiosk_style_post(session_id: str):
        s = sessions.load(session_id)
        paths = storage.session_paths(session_id)
        from PIL import Image

        # Update style choices
        s.filter_id = request.form.get("filter_id", s.filter_id)
        s.background_id = request.form.get("background_id", s.background_id)
        s.motion_mode = request.form.get("motion_mode", s.motion_mode)
        s.overlay_path = request.form.get("overlay_path", s.overlay_path).strip()
        try:
            s.motion_frames = int(request.form.get("motion_frames", s.motion_frames))
        except Exception:
            pass
        try:
            s.motion_fps = int(request.form.get("motion_fps", s.motion_fps))
        except Exception:
            pass

        # Ensure we have selected photos; fallback to first N captures
        need = int(s.layout_id or "4")
        rels = s.selected or s.captures[:need]
        if len(rels) < need:
            return redirect(url_for("kiosk_select", session_id=session_id))

        photos = []
        for rel in rels:
            abs_p = os.path.join(paths.session_dir, rel)
            img = Image.open(abs_p).convert("RGB")
            img = apply_filter(img, s.filter_id)
            photos.append(img)

        # Overlay PNG path (if provided)
        overlay_path = None
        if s.overlay_path:
            overlay_abs = os.path.join(paths.session_dir, s.overlay_path)
            if os.path.exists(overlay_abs):
                overlay_path = overlay_abs

        final_img = composite_layout(photos, s.layout_id, overlay_path=overlay_path)
        final_path = os.path.join(paths.exports_dir, "final.jpg")
        # Tăng quality lên 100 (maximum) để có chất lượng cao nhất
        save_jpg(final_img, final_path, quality=100)
        s.export_file = os.path.relpath(final_path, paths.session_dir).replace("\\", "/")

        # Create GIF from video frames with same layout as JPG
        # Mỗi ô trong layout là video 5s trước khi chụp của từng ảnh đã chọn
        gif_frames = []
        
        # Lấy tất cả video frames của các ảnh đã chọn
        video_frames_by_photo = {}
        max_frames = 0
        
        print(f"[GIF] Selected photos (rels): {rels}")
        print(f"[GIF] Available video_frames keys: {list(s.video_frames.keys())}")
        
        for i, rel in enumerate(rels):
            print(f"[GIF] Processing photo {i+1}: {rel}")
            if rel in s.video_frames and s.video_frames[rel]:
                frame_list = []
                for frame_rel in s.video_frames[rel]:
                    frame_abs = os.path.join(paths.session_dir, frame_rel)
                    if os.path.exists(frame_abs):
                        frame_img = Image.open(frame_abs).convert("RGB")
                        frame_img = apply_filter(frame_img, s.filter_id)
                        frame_list.append(frame_img)
                if frame_list:
                    # Dùng index làm key để đảm bảo thứ tự đúng
                    video_frames_by_photo[i] = frame_list
                    max_frames = max(max_frames, len(frame_list))
                    print(f"[GIF] Loaded {len(frame_list)} video frames for photo {i+1} ({rel})")
                else:
                    print(f"[GIF] No valid frames found for photo {i+1} ({rel})")
            else:
                print(f"[GIF] No video frames found for photo {i+1} ({rel})")
        
        # Nếu không có video frames, dùng ảnh tĩnh
        if not video_frames_by_photo:
            # Fallback: use static photos
            for i, photo in enumerate(photos):
                video_frames_by_photo[i] = [photo]
            max_frames = 1
        
        # Tạo GIF frames: mỗi frame là composite layout của các video frames tại cùng thời điểm
        fps = max(8, min(int(s.motion_fps or 10), 15))  # Default 10 FPS
        duration_ms = int(1000 / fps)
        
        print(f"[GIF] Creating GIF with {len(rels)} photos, max {max_frames} frames per video")
        print(f"[GIF] video_frames_by_photo keys: {list(video_frames_by_photo.keys())}")
        
        for frame_idx in range(max_frames):
            # Lấy frame tại index này từ mỗi video (hoặc frame cuối nếu hết)
            # Mỗi ô sẽ có video riêng của ảnh tương ứng
            frame_photos = []
            for i, rel in enumerate(rels):
                # Dùng index i làm key thay vì rel để đảm bảo thứ tự đúng
                if i in video_frames_by_photo:
                    frames = video_frames_by_photo[i]
                    # Lấy frame tại index này từ video của ảnh này
                    frame_idx_actual = min(frame_idx, len(frames) - 1)
                    frame_img = frames[frame_idx_actual].copy()  # Copy để tránh reference chung
                    frame_photos.append(frame_img)
                    if frame_idx == 0 and i < 2:  # Chỉ log 2 ảnh đầu để không spam
                        print(f"[GIF] Frame {frame_idx}: Photo {i+1} ({rel}) using video frame {frame_idx_actual}/{len(frames)-1}")
                else:
                    # Fallback: dùng ảnh tĩnh của ảnh này
                    if i < len(photos):
                        frame_photos.append(photos[i].copy())  # Copy để tránh reference chung
                        if frame_idx == 0 and i < 2:
                            print(f"[GIF] Frame {frame_idx}: Photo {i+1} ({rel}) using static photo (no video)")
                    else:
                        # Nếu không có ảnh, dùng ảnh đầu tiên
                        frame_photos.append(photos[0].copy() if photos else Image.new("RGB", (640, 480), (255, 255, 255)))
            
            # Composite layout giống như JPG - mỗi ô là frame từ video tương ứng
            gif_frame = composite_layout(frame_photos, s.layout_id, overlay_path=overlay_path)
            gif_frames.append(gif_frame)
        
        print(f"[GIF] Created {len(gif_frames)} frames for GIF")
        
        # Boomerang mode: forward + reverse
        if s.motion_mode == "boomerang" and len(gif_frames) >= 2:
            seq = gif_frames + gif_frames[-2:0:-1]
        else:
            seq = gif_frames

        # Save GIF
        gif_path = os.path.join(paths.exports_dir, "final.gif")
        ensure_dir(os.path.dirname(os.path.abspath(gif_path)))
        if seq:
            seq[0].save(
                gif_path,
                save_all=True,
                append_images=seq[1:],
                duration=duration_ms,
                loop=0,
                optimize=True,
            )
            s.export_gif = os.path.relpath(gif_path, paths.session_dir).replace("\\", "/")

        s.status = "review"
        sessions.save(s)
        return redirect(url_for("kiosk_lead", session_id=session_id))

    @app.get("/kiosk/<session_id>/share")
    def kiosk_share(session_id: str):
        s = sessions.load(session_id)
        paths = storage.session_paths(session_id)
        
        # Try to upload to cloud and get public URL
        share_url = None
        cloud_urls = {}
        cloud_upload_error = None
        
        # Only try cloud upload if enabled
        if cfg.cloud_upload_enabled:
            try:
                # Upload JPG if exists
                if s.export_file:
                    jpg_abs = os.path.join(paths.session_dir, s.export_file)
                    if os.path.exists(jpg_abs):
                        print(f"[Cloud Upload] Uploading JPG for session {session_id}...")
                        result = marketing.cloud_upload(jpg_abs, {"session_id": session_id, "type": "jpg"})
                        cloud_urls["jpg"] = result.public_url
                        share_url = result.public_url  # Default to JPG URL
                        print(f"[Cloud Upload] JPG uploaded: {result.public_url}")
                
                # Upload GIF if exists
                if s.export_gif:
                    gif_abs = os.path.join(paths.session_dir, s.export_gif)
                    if os.path.exists(gif_abs):
                        print(f"[Cloud Upload] Uploading GIF for session {session_id}...")
                        result = marketing.cloud_upload(gif_abs, {"session_id": session_id, "type": "gif"})
                        cloud_urls["gif"] = result.public_url
                        if not share_url:
                            share_url = result.public_url
                        print(f"[Cloud Upload] GIF uploaded: {result.public_url}")
                
                # If cloud upload successful, use cloud URL
                if share_url:
                    s.share_url = share_url
                    s.cloud_urls = cloud_urls
                    sessions.save(s)
                    print(f"[Cloud Upload] Success! Share URL: {share_url}")
            except Exception as e:
                cloud_upload_error = str(e)
                print(f"[Cloud Upload] Error: {e}")
                import traceback
                traceback.print_exc()
        
        # Fallback to local URL if cloud upload not enabled or failed
        if not share_url:
            # Use actual IP address instead of localhost for network access
            base_url = cfg.base_url
            if "127.0.0.1" in base_url or "localhost" in base_url:
                # Replace localhost with actual IP
                local_ip = get_local_ip()
                if "127.0.0.1" in base_url:
                    base_url = base_url.replace("127.0.0.1", local_ip)
                elif "localhost" in base_url:
                    base_url = base_url.replace("localhost", local_ip)
            share_url = f"{base_url}/p/{session_id}"
            s.share_url = share_url
            sessions.save(s)
            if not cfg.cloud_upload_enabled:
                print(f"[Cloud Upload] Not enabled, using local URL: {share_url}")
            else:
                print(f"[Cloud Upload] Failed, using local URL: {share_url}")
        
        # Generate QR code
        qr_path = os.path.join(paths.exports_dir, "qr.png")
        qr.make_png(share_url, qr_path)
        rel_qr = os.path.relpath(qr_path, paths.session_dir).replace("\\", "/")
        return render_template("kiosk_share.html", session=s, qr_relpath=rel_qr, cloud_urls=cloud_urls)

    @app.get("/kiosk/<session_id>/done")
    def kiosk_done(session_id: str):
        s = sessions.load(session_id)
        s.status = "done"
        sessions.save(s)
        # Stop camera preview when done (optional - can keep running for next session)
        # camera.close()
        return render_template("kiosk_done.html", session=s)

    @app.post("/api/camera/stop")
    def api_camera_stop():
        """Stop camera preview (for testing/debugging)"""
        try:
            camera.close()
            return jsonify({"ok": True, "message": "Camera stopped"})
        except Exception as e:
            return jsonify({"ok": False, "error": str(e)}), 500

    @app.post("/api/camera/restart")
    def api_camera_restart():
        """Restart camera (for recovery)"""
        try:
            camera.close()
            time.sleep(0.5)  # Brief pause before reopening
            camera.start_preview(fps=15, jpeg_quality=70, max_width=960)
            st = camera.status()
            return jsonify({"ok": st.ok, "message": st.message})
        except Exception as e:
            return jsonify({"ok": False, "error": str(e)}), 500

    # ----------------------
    # Microsite
    # ----------------------
    @app.get("/p/<session_id>")
    def microsite(session_id: str):
        s = sessions.load(session_id)
        return render_template("microsite.html", session=s)

    @app.get("/p/<session_id>/file/<path:relpath>")
    def microsite_file(session_id: str, relpath: str):
        paths = storage.session_paths(session_id)
        abs_path = os.path.abspath(os.path.join(paths.session_dir, relpath))
        # basic path traversal guard
        if not abs_path.startswith(os.path.abspath(paths.session_dir)):
            abort(404)
        if not os.path.exists(abs_path):
            abort(404)
        return send_file(abs_path, as_attachment=True)

    # ----------------------
    # Admin dashboard
    # ----------------------
    @app.get("/admin")
    def admin():
        jobs = queue.list_jobs(limit=100)
        # Get available cameras
        try:
            cameras = list_available_cameras(max_check=10)
        except Exception:
            cameras = []
        return render_template("admin.html", queue_state=queue.state, jobs=jobs, cfg=cfg, cameras=cameras)

    @app.post("/admin/enqueue/test")
    def admin_enqueue_test():
        job = Job(
            job_id=uuid.uuid4().hex,
            created_at_ms=int(time.time() * 1000),
            job_type="cloud_upload",
            payload={"session_id": "test", "file_path": "missing"},
        )
        queue.enqueue(job)
        return redirect(url_for("admin"))

    @app.get("/api/camera/list")
    def api_camera_list():
        """List all available cameras"""
        try:
            cameras = list_available_cameras(max_check=10)
            return jsonify({
                "ok": True,
                "cameras": [
                    {
                        "index": cam.index,
                        "name": cam.name,
                        "available": cam.available,
                        "current": cam.index == cfg.camera_index
                    }
                    for cam in cameras
                ]
            })
        except Exception as e:
            return jsonify({"ok": False, "error": str(e)}), 500

    @app.post("/api/camera/switch")
    def api_camera_switch():
        """Switch to a different camera"""
        try:
            data = request.get_json()
            new_index = int(data.get("camera_index", cfg.camera_index))
            
            # Try to change camera
            success = camera.change_camera(new_index)
            if not success:
                return jsonify({"ok": False, "error": f"Failed to switch to camera {new_index}"}), 400
            
            # Restart preview if it was running
            try:
                camera.start_preview(fps=30, jpeg_quality=75, max_width=960)
            except Exception:
                pass
            
            # Update .env file
            env_path = ".env"
            if os.path.exists(env_path):
                # Read current .env
                with open(env_path, "r", encoding="utf-8") as f:
                    lines = f.readlines()
                
                # Update PHOTOBOOTH_CAMERA_INDEX
                updated = False
                new_lines = []
                for line in lines:
                    if line.startswith("PHOTOBOOTH_CAMERA_INDEX="):
                        new_lines.append(f"PHOTOBOOTH_CAMERA_INDEX={new_index}\n")
                        updated = True
                    else:
                        new_lines.append(line)
                
                # If not found, add it
                if not updated:
                    new_lines.append(f"PHOTOBOOTH_CAMERA_INDEX={new_index}\n")
                
                # Write back
                with open(env_path, "w", encoding="utf-8") as f:
                    f.writelines(new_lines)
            
            return jsonify({
                "ok": True,
                "message": f"Switched to camera {new_index}",
                "camera_index": new_index
            })
        except Exception as e:
            return jsonify({"ok": False, "error": str(e)}), 500

    return app


def main() -> None:
    app = create_app()
    # Listen on all interfaces (0.0.0.0) to allow access from other devices on network
    # This allows QR codes to work from any device on the same network
    # In production, use Gunicorn instead: gunicorn wsgi:app
    import os
    port = int(os.getenv("PORT", "5000"))
    debug = os.getenv("FLASK_DEBUG", "False").lower() == "true"
    app.run(host="0.0.0.0", port=port, debug=debug)


if __name__ == "__main__":
    main()


