// 批量把 LaTeX 渲染成 KaTeX 的静态 HTML。stdin: [{tex, display}] → stdout: [{html}]
import katex from "katex";
import fs from "fs";

const items = JSON.parse(fs.readFileSync(0, "utf8"));
const out = items.map(({ tex, display }) => {
  try {
    return { html: katex.renderToString(tex, {
      displayMode: !!display,
      throwOnError: true,
      strict: false,
      trust: false,
      output: "html",
    }) };
  } catch (error) {
    return { error: error.message };
  }
});
fs.writeFileSync(1, JSON.stringify(out));
