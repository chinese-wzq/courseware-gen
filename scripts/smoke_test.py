#!/usr/bin/env python3
"""可选：用无头浏览器做机械运行时检查（不评价视觉效果）。

只检查「功能是否真的能跑」：图像是否渲染、滑块/预设是否重绘、自测与字号是否响应、
公式是否出现假滚动条、手机端是否横向溢出、控制台是否报错。
需要 playwright + chromium；环境不具备时直接跳过，不影响主流程。

用法: python3 smoke_test.py --file 课件.html [--chromium /usr/bin/chromium]
"""
import argparse
import shutil
import sys
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print("SKIP: 未安装 playwright，跳过运行时检查（静态质检仍以 check.py 为准）")
    sys.exit(0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", required=True)
    ap.add_argument("--chromium", default=shutil.which("chromium") or shutil.which("google-chrome"))
    args = ap.parse_args()
    url = Path(args.file).resolve().as_uri()
    errors, failures = [], []

    with sync_playwright() as p:
        launch = {"headless": True, "args": ["--no-sandbox"]}
        if args.chromium and Path(args.chromium).exists():
            launch["executable_path"] = args.chromium
        browser = p.chromium.launch(**launch)
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.on("pageerror", lambda e: errors.append("JS 异常: %s" % e))
        page.on("console", lambda m: errors.append("控制台错误: %s" % m.text) if m.type == "error" else None)
        page.goto(url)
        page.wait_for_timeout(500)

        plots = page.locator(".plot-box .plot-svg").count()
        shot_imgs = page.locator(".figure img[data-zoom]").count()
        shots_ok = 0
        for i in range(shot_imgs):
            el = page.locator(".figure img[data-zoom]").nth(i)
            if el.evaluate("el => el.complete && el.naturalWidth > 0"):
                shots_ok += 1
        if plots + shots_ok == 0:
            failures.append("没有任何图像被渲染")
        print("图像渲染: 动态图 %d 个 / 课堂配图 %d 张（解码成功 %d）" % (plots, shot_imgs, shots_ok))
        if shot_imgs and shots_ok < shot_imgs:
            failures.append("有课堂配图未成功解码 (%d/%d)" % (shots_ok, shot_imgs))

        zoom = page.locator(".figure img[data-zoom]").first
        if zoom.count():
            zoom.scroll_into_view_if_needed()
            zoom.click()
            page.wait_for_timeout(220)
            if not page.locator(".cw-lb.is-open").count():
                failures.append("点击课堂配图未打开放大视图")
            else:
                big = page.locator(".cw-lb.is-open .cw-lb-img").first
                if not big.evaluate("el => el.complete && el.naturalWidth > 0"):
                    failures.append("放大视图中的图片未加载")
                nxt = page.locator(".cw-lb-next").first
                if nxt.count() and not nxt.is_disabled():
                    nxt.click()
                    page.wait_for_timeout(150)
                page.keyboard.press("Escape")
                page.wait_for_timeout(180)
                if page.locator(".cw-lb.is-open").count():
                    failures.append("Esc 无法关闭放大视图")
                else:
                    print("配图放大 / 切换 / Esc 关闭: OK")

        slider = page.locator("input[data-param]").first
        if slider.count():
            pid = slider.get_attribute("data-plot")
            sel = "#%s .plot-svg path" % pid
            if not page.locator(sel).count():
                # 容器可能没有 id（节点式配置），退回页面内全部 plot
                sel = ".plot-box .plot-svg path"
            def curve_snapshot():
                # 取全部 path 的 d 拼起来比较：有 series 时首条 path 是辅助曲线，
                # 只比 path.first 会误判「滑块未重绘」
                return page.locator(sel).evaluate_all(
                    "els => els.map(e => e.getAttribute('d') || '').join('|')")
            before = curve_snapshot()
            slider.evaluate("el => { const v = Math.min(Number(el.max), Number(el.min) + (Number(el.max)-Number(el.min))*0.8); el.value = String(v); el.dispatchEvent(new Event('input',{bubbles:true})); }")
            page.wait_for_timeout(180)
            after = curve_snapshot()
            if not before or before == after:
                failures.append("滑块拖动后曲线未重绘")
            else:
                print("滑块重绘: OK（比较 %d 条 path）" % len(after.split("|")))

        chip = page.locator("[data-preset]").nth(1)
        if chip.count():
            pid = chip.get_attribute("data-plot")
            chip.click()
            page.wait_for_timeout(120)
            if not page.locator("#%s .plot-svg path" % pid).count():
                failures.append("预设切换后图像消失")
            else:
                print("预设切换: OK")

        opt = page.locator(".quiz-item .quiz-option").first
        if opt.count():
            opt.click()
            if not page.locator(".quiz-item").first.locator(".quiz-option.correct").count():
                failures.append("自测题点击后未标出正确答案")
            else:
                print("自测反馈: OK")

        math_hits = page.evaluate("""() => {
          const bad = [];
          document.querySelectorAll('.lesson-section .math').forEach(el => {
            const cs = getComputedStyle(el);
            const scrolls = cs.overflowX === 'auto' || cs.overflowX === 'scroll' || cs.overflowX === 'hidden';
            if (scrolls || (el.clientWidth > 0 && el.scrollWidth > el.clientWidth + 1)) {
              bad.push('内联公式: ' + (el.textContent || '').trim().slice(0, 24));
            }
          });
          document.querySelectorAll('.formula,.equation').forEach(el => {
            const ov = el.scrollWidth - el.clientWidth;
            if (ov > 2 && !el.classList.contains('is-scroll')) {
              bad.push('公式溢出未进入可滑动状态: ' + (el.textContent || '').trim().slice(0, 24));
            }
          });
          return bad;
        }""")
        if math_hits:
            failures.append("公式出现假滚动条或溢出状态不同步: %s" % math_hits[:3])
        else:
            print("公式滚动: OK（无假滚动条）")

        font = page.locator("[data-font-toggle]").first
        before = page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--font-scale').trim()")
        font.click()
        after = page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--font-scale').trim()")
        if before == after:
            failures.append("字号按钮无效")
        else:
            print("字号切换: %s → %s" % (before, after))

        compare = page.locator("[data-rigor-compare]").first
        if compare.count():
            compare.click()
            page.wait_for_timeout(120)
            total_r = page.locator("details.rigorous").count()
            opened_r = page.locator("details.rigorous[open]").count()
            if total_r and opened_r != total_r:
                failures.append("并排对照未展开全部严格解答 (%d/%d)" % (opened_r, total_r))
            else:
                print("双轨对照: %d 道严格解答已展开" % total_r)
            ex = page.locator("details.example.is-compare[open]").first
            if ex.count():
                sol = ex.locator(".solution").first.bounding_box()
                rig = ex.locator("details.rigorous").first.bounding_box()
                if sol and rig:
                    if abs(sol["y"] - rig["y"]) > 40 or abs(sol["x"] - rig["x"]) < 40:
                        failures.append("桌面端两种解答未左右并排")
                    else:
                        print("桌面并排: OK")
            compare.click()

        complete = page.locator("[data-complete]").first
        if complete.count():
            sid = complete.get_attribute("data-complete")
            complete.click()
            nav = page.locator('[data-nav-for="%s"]' % sid)
            toc = page.locator('[data-toc-for="%s"]' % sid)
            if not nav.count() or "is-done" not in (nav.get_attribute("class") or ""):
                failures.append("打卡后底部导航未变为完成态")
            elif nav.locator("span").inner_text().strip() != "✓":
                failures.append("打卡后底部导航未显示完成标记")
            else:
                print("导航完成态: OK")
            if not toc.count() or "is-done" not in (toc.get_attribute("class") or ""):
                failures.append("打卡后侧栏目录未变为完成态")

        page.set_viewport_size({"width": 375, "height": 812})
        page.wait_for_timeout(200)
        sw = page.evaluate("document.documentElement.scrollWidth")
        iw = page.evaluate("window.innerWidth")
        bottom = page.locator(".bottom-nav").is_visible()
        side = page.locator(".side").is_visible()
        if sw > iw + 1:
            failures.append("手机端横向溢出 (%d > %d)" % (sw, iw))
        if not bottom or side:
            failures.append("手机端导航形态不对")
        print("手机端: scrollWidth %d / innerWidth %d，底部导航 %s，侧栏 %s" %
              (sw, iw, "显示" if bottom else "隐藏", "显示" if side else "隐藏"))

        # ---- 底部导航：全部章节都在，模块多时可横向滑动 ----
        n_sec = page.locator(".lesson-section").count()
        n_nav = page.locator(".bottom-nav a").count()
        if n_nav != n_sec:
            failures.append("底部导航 %d 项 ≠ 章节 %d 个（模块多时被截断）" % (n_nav, n_sec))
        else:
            nav_sw, nav_cw = page.evaluate(
                "() => { const n = document.querySelector('.bottom-nav');"
                " return n ? [n.scrollWidth, n.clientWidth] : [0, 0]; }")
            if n_sec >= 6 and nav_sw <= nav_cw + 2:
                failures.append("模块 %d 个但底部导航未横向滑动（内容 %d / 可见 %d）" % (n_sec, nav_sw, nav_cw))
            print("底部导航: %d 项 / 章节 %d 个，内容宽 %d / 可见 %d%s" %
                  (n_nav, n_sec, nav_sw, nav_cw, "（可横滑）" if nav_sw > nav_cw + 2 else ""))

        # ---- 结课清单：勾选后计数实时同步 ----
        def count_label(scope):
            lab = scope.locator("[data-check-count]")
            return lab.first if lab.count() else scope.locator("xpath=..").locator("[data-check-count]").first

        cl = page.locator("[data-checklist]").first
        if cl.count():
            boxes = cl.locator('input[type="checkbox"]')
            ncb = boxes.count()
            for i in range(ncb):
                if not boxes.nth(i).is_checked():
                    boxes.nth(i).check()
            page.wait_for_timeout(150)
            txt = count_label(cl).inner_text().strip()
            if ncb and ("%d / %d" % (ncb, ncb)) not in txt:
                failures.append("勾选 %d 项后计数未同步：%s" % (ncb, txt.replace("\n", " ")))
            else:
                print("清单计数: OK（%s）" % txt.replace("\n", " "))

        # ---- 刷新后：自测作答与清单勾选都应保留 ----
        page.reload(wait_until="load")
        page.wait_for_timeout(400)
        item = page.locator(".quiz-item").first
        if item.count():
            chosen = item.locator(".quiz-option.chosen").count()
            if not chosen:
                failures.append("刷新后自测作答状态丢失")
            else:
                score_txt = page.locator("[data-cw-score]").first.inner_text().strip()
                print("自测持久化: OK（刷新后仍标出所选，得分 %s）" % score_txt)
        cl2 = page.locator("[data-checklist]").first
        if cl2.count():
            n_checked = cl2.locator('input[type="checkbox"]:checked').count()
            txt2 = count_label(cl2).inner_text().strip()
            if n_checked == 0 or ("%d /" % n_checked) not in txt2:
                failures.append("刷新后清单勾选丢失（%d 项已勾，显示 %s）" %
                                (n_checked, txt2.replace("\n", " ")))
            else:
                print("清单持久化: OK（%d 项，显示 %s）" % (n_checked, txt2.replace("\n", " ")))

        if compare.count():
            compare.click()
            page.wait_for_timeout(150)
            sw2 = page.evaluate("document.documentElement.scrollWidth")
            if sw2 > iw + 1:
                failures.append("手机端对照模式横向溢出 (%d > %d)" % (sw2, iw))
            else:
                print("手机端对照模式: 无横向溢出")

        browser.close()

    if errors:
        failures.extend(errors)
    if failures:
        for f in failures:
            print("FAIL " + f)
        sys.exit(1)
    print("RUNTIME OK — 机械功能全部通过（观感请交给用户目视验证）")


if __name__ == "__main__":
    main()
