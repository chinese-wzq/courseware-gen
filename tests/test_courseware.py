"""课件构建与质检的端到端回归测试。"""
import base64
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
FORMULA = "<span class='extra math' title='比较 > 0'>a&gt;0</span>"
EXAMPLE = """<details open class='is-homework example'><summary>题目</summary>
<div class='explanation solution'>易读解析</div>
<details class='rigorous'><summary>考场解答</summary><p class='rigor-conclude'>结论</p></details>
</details>"""


class CoursewareTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / "课件源" / "lesson.cw.html"
        self.source.parent.mkdir()
        self.output = self.root / "lesson.html"
        self.figure = self.source.parent / "板书.svg"
        self.figure.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="1" height="1"/>')

    def invoke(self, script, *args):
        return subprocess.run([sys.executable, "-B", str(SCRIPTS / script), *args],
                              cwd=self.root, capture_output=True, text=True)

    def build(self, formula=FORMULA, example=EXAMPLE, flags=("--embed-images", "--katex")):
        self.source.write_text(
            '<section class="lesson-section" id="s1" data-short="推导" data-toc="01 推导">\n'
            + formula + '\n<img data-zoom src="板书.svg" alt="板书">\n' + example +
            '\n<button data-complete="s1">完成</button></section>\n'
            '<section class="lesson-section" id="s2" data-short="自测" data-toc="02 自测">'
            '<button data-complete="s2">完成</button></section>')
        return self.invoke("build.py", "--content", self.source, "--out", self.output, *flags)

    def check(self, *args):
        return self.invoke("check.py", "--file", self.output, "--content", self.source, *args)

    def test_entities_and_relative_image(self):
        result = self.build()
        self.assertEqual(result.returncode, 0, result.stderr)
        html = self.output.read_text()
        self.assertIn('class="katex-html"', html)
        self.assertNotIn('class="katex-error"', html)
        payload = base64.b64encode(self.figure.read_bytes()).decode("ascii")
        self.assertIn("data:image/svg+xml;base64," + payload, html)
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_bad_formula_preserves_previous_output(self):
        self.output.write_text("上一版")
        result = self.build(formula=r'<div class="formula">\frac{</div>')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("第 2 行", result.stderr)
        self.assertIn(r"\frac{", result.stderr)
        self.assertEqual(self.output.read_text(), "上一版")

    def test_checker_flags_each_formula_and_image(self):
        mixed = FORMULA + '<div class="equation">尚未渲染</div>'
        self.assertEqual(self.build(formula=mixed, flags=()).returncode, 0)
        result = self.check()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout.count("缺少 KaTeX 渲染结果"), 2)
        self.assertIn("图片未内嵌：板书.svg", result.stdout)

        self.assertEqual(self.build(formula=mixed).returncode, 0)
        self.output.write_text(self.output.read_text().replace('class="katex"', 'class="katex-error"', 1))
        result = self.check()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("KaTeX 错误", result.stdout)
        self.assertEqual(result.stdout.count("缺少 KaTeX 渲染结果"), 1)

    def test_checker_rejects_math_scroll_container(self):
        self.source.write_text(
            '<script type="application/json" id="cw-meta">'
            '{"title":"t","customStyle":".lesson-section .math{display:inline-block;overflow-x:auto}"}'
            '</script>'
            '<section class="lesson-section" id="s1" data-short="推导" data-toc="01 推导">'
            + FORMULA +
            '<button data-complete="s1">完成</button></section>'
            '<section class="lesson-section" id="s2" data-short="自测" data-toc="02 自测">'
            '<button data-complete="s2">完成</button></section>', encoding="utf-8")
        result = self.invoke("build.py", "--content", self.source, "--out", self.output,
                             "--katex", "--embed-images")
        self.assertEqual(result.returncode, 0, result.stderr)
        result = self.check()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("假滚动条", result.stdout)

    def test_answers_must_belong_to_the_example(self):
        for removed, message in (("solution", "缺少易读解析 .solution"),
                                 ("rigorous", "缺少考场标准解答 details.rigorous")):
            with self.subTest(removed=removed):
                incomplete = EXAMPLE.replace(removed, "other")
                # 相邻题与例题外的同名组件不能替本题补足解答。
                fragment = incomplete + '<div class="solution"></div><details class="rigorous"></details>' + EXAMPLE
                self.assertEqual(self.build(example=fragment).returncode, 0)
                result = self.check()
                self.assertNotEqual(result.returncode, 0)
                errors = [line for line in result.stdout.splitlines() if line.startswith("FAIL")]
                self.assertEqual(len(errors), 1, errors)
                self.assertIn("第 1 道例题", errors[0])
                self.assertIn(message, errors[0])


if __name__ == "__main__":
    unittest.main()
