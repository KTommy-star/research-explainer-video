## 浏览器工具

[在线使用](https://ktommy-star.github.io/research-explainer-video/tool/)

导入论文文字层或讲稿，按原句切分和调整镜头，添加原图与自有旁白。最多 24 镜、180 秒。优先使用 WebCodecs 和 Mediabunny 在工作线程中编码 MP4 或 WebM，兼容录制需保持前台。工程 ZIP 可重新载入，storyboard.json 可继续在本地版编辑。原文、证据与配音仍需校对，未自动进行论文语义审查。

文件在浏览器中处理。页面和运行依赖由本站提供。工具源码在 `tool/`，构建脚本按锁文件生成 `tool/vendor/` 和组件许可。建议用 Node.js 24，从仓库根目录运行。

```sh
npm ci --prefix site/src --ignore-scripts
npm run build --prefix site/src
node --test site/src/tool.test.mjs
python3 site/src/build_site.py
```
