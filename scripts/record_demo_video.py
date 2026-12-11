"""Record a smooth 1440x900 walkthrough demo video of Sarkari Saathi (http://localhost:8000).

Requires `playwright` and system Chrome or Edge plus `ffmpeg`.
Outputs: `reports/demo/sarkari_saathi_demo.mp4`
"""

from __future__ import annotations

import shutil
import subprocess
import time
from pathlib import Path

from playwright.sync_api import Page, sync_playwright


def smooth_scroll(page: Page, delta_y: int, steps: int = 12) -> None:
    step_y = delta_y / steps
    for _ in range(steps):
        page.mouse.wheel(0, step_y)
        time.sleep(0.04)


def main() -> None:
    out_dir = Path("reports/demo")
    tmp_dir = out_dir / "_tmp_video"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    final_mp4 = out_dir / "sarkari_saathi_demo.mp4"

    with sync_playwright() as p:
        browser = p.chromium.launch(
            channel="chrome",
            headless=True,
            args=["--disable-gpu-sandbox"],
        )
        context = browser.new_context(
            viewport={"width": 1440, "height": 900},
            record_video_dir=str(tmp_dir),
            record_video_size={"width": 1440, "height": 900},
        )
        page = context.new_page()

        # 1. Open Ask Assistant & showcase hero + Top Match
        page.goto("http://localhost:8000/", wait_until="networkidle")
        time.sleep(2.5)
        smooth_scroll(page, 260)
        time.sleep(2.0)

        # 2. Switch internal Spotlight tabs: Quick Facts -> Before vs After
        page.get_by_role("button", name="📋 पात्रता व दस्तावेज़ (Quick Facts)").click()
        time.sleep(2.2)
        page.get_by_role("button", name="⚖️ Before vs After").click()
        time.sleep(2.8)

        # 3. Scroll up, click Girls Scholarship chip & switch back to Hindi Guide
        page.evaluate("window.scrollTo({top: 0, behavior: 'smooth'})")
        time.sleep(0.8)
        page.get_by_role("button", name="🎓 बेटियों की छात्रवृत्ति").click()
        time.sleep(1.5)
        page.get_by_role("button", name="✨ हिंदी मार्गदर्शिका (Hindi Guide)").click()
        time.sleep(2.2)

        # 4. Open Eligibility Finder tab
        page.get_by_role("button", name="Eligibility Finder").click()
        time.sleep(1.6)
        page.locator("select").first.select_option("Rajasthan")
        time.sleep(1.0)
        page.get_by_role("button", name="Women / SHG").click()
        time.sleep(1.8)
        smooth_scroll(page, 280)
        time.sleep(1.2)
        page.get_by_role("button", name="पूरी हिंदी गाइड पढ़ें").first.click()
        time.sleep(2.5)
        page.get_by_role("button", name="Close modal").click()
        time.sleep(0.8)

        # 5. Open Before vs After Evaluation tab
        page.evaluate("window.scrollTo({top: 0, behavior: 'smooth'})")
        time.sleep(0.6)
        page.get_by_role("button", name="Before vs After", exact=True).click()
        time.sleep(2.2)
        smooth_scroll(page, 420)
        time.sleep(2.5)
        smooth_scroll(page, 460)
        time.sleep(2.2)

        # 6. Open Methodology & Team tab
        page.evaluate("window.scrollTo({top: 0, behavior: 'smooth'})")
        time.sleep(0.6)
        page.get_by_role("button", name="Methodology & Team").click()
        time.sleep(2.8)

        video_path = Path(page.video.path()) if page.video else None
        context.close()
        browser.close()

    if not video_path or not video_path.exists():
        raise RuntimeError("Playwright failed to save raw video file.")

    ffmpeg_exe = shutil.which("ffmpeg")
    if not ffmpeg_exe:
        raise RuntimeError("ffmpeg not found on PATH.")

    subprocess.run(
        [
            ffmpeg_exe,
            "-y",
            "-i",
            str(video_path),
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-preset",
            "medium",
            "-crf",
            "20",
            "-movflags",
            "+faststart",
            str(final_mp4),
        ],
        check=True,
    )
    shutil.rmtree(tmp_dir, ignore_errors=True)
    print(f"Recorded MP4 demo video: {final_mp4} ({final_mp4.stat().st_size / (1024*1024):.2f} MB)")


if __name__ == "__main__":
    main()
