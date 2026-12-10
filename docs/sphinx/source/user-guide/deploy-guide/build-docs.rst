文档构建
==============

本章节介绍QCOS项目文档的编译方法，包含Sphinx文档和OpenAPI文档的统一构建流程。

.. contents:: 目录
   :local:
   :depth: 3

编译Sphinx文档和OpenAPI文档
---------------------------------

推荐在qcos-sandbox容器环境中完成文档编译，确保依赖环境一致性，具体步骤如下：

.. code-block:: shell

   # 进入编译脚本目录
   cd build-scripts
   # 执行文档编译脚本，自动生成Sphinx文档和OpenAPI文档
   ./build-docs.sh
   # Build HTML documentation only
   ./build-docs.sh -t html
   # Build PDF documentation only
   ./build-docs.sh --type pdf
   # Build both documentation types explicitly
   ./build-docs.sh -t html -t pdf

构建完成后，说明指导文档会生成到docs/sphinx/dist目录下，而API文档会生成到docs/openapi-docs/dist/目录下:

html文档：docs/sphinx/dist/html/index.html，可通过浏览器打开HTML格式文档查看。

pdf文档：docs/sphix/dist/pdf/qcos-full-doc.pdf，可通过pdf阅读器查看文档。

openapi文档：docs/openapi-docs/dist/qcos-api-docs.html，可通过浏览器打开HTML格式文档查看。

WebUI开发环境会将 ``docs/sphinx/dist/html`` 挂载到Vite的 ``public/docs`` 目录。HTML文档构建完成后，重新创建 ``qcos-webui-dev`` 容器，即可通过 ``http://{QCOS_WEBUI_IP}:18401/docs/index.html`` 访问。生产环境的WebUI镜像会在构建时自动包含HTML文档，无需单独挂载。
