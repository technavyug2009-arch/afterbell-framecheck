import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from afterbell_framecheck.scan import scan_video, WIDTH, HEIGHT

@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg required")
class IntegrationTests(unittest.TestCase):
    def test_real_decode_report_and_cli(self):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"test.mp4"
            frames=[]
            for i in range(120):
                frame=bytearray([110]*(WIDTH*HEIGHT))
                x=i%(WIDTH-12)
                for y in range(20,32):
                    frame[y*WIDTH+x:y*WIDTH+x+12]=bytes([205]*12)
                frames.append(bytes(frame))
            frames[24]=bytes(WIDTH*HEIGHT)
            frames[48:84]=[frames[48]]*36
            subprocess.run(["ffmpeg","-nostdin","-v","error","-f","rawvideo","-pixel_format","gray",
                            "-video_size",f"{WIDTH}x{HEIGHT}","-framerate","24","-i","-",
                            "-c:v","libx264","-crf","0","-pix_fmt","yuv420p",str(path)],
                           input=b"".join(frames),check=True,timeout=30)
            before=hashlib.sha256(path.read_bytes()).hexdigest()
            report=scan_video(path)
            self.assertEqual(report["frame_count"],120)
            self.assertIn("possible_dark_flash",report["summary"])
            self.assertIn("possible_freeze",report["summary"])
            proc=subprocess.run([sys.executable,"-m","afterbell_framecheck",str(path),"--json","--fail-on-findings"],
                                text=True,capture_output=True,timeout=30)
            self.assertEqual(proc.returncode,2,proc.stderr)
            self.assertEqual(json.loads(proc.stdout)["frame_count"],120)
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),before)

if __name__ == "__main__":
    unittest.main()
