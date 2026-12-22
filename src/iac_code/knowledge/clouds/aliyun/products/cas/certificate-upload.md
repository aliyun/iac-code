# CAS 已有证书上传与 CLI 排障

已有 SSL 证书可通过[控制台上传](https://help.aliyun.com/zh/ssl-certificate/upload-an-ssl-certificate)。优先在受信任的控制台导入，不要把私钥贴进对话、命令行或日志。自动化时由受控程序安全读取材料，调用 [UploadUserCertificate](https://help.aliyun.com/zh/ssl-certificate/developer-reference/api-cas-2020-04-07-uploadusercertificate)，产品为 `cas`，API 版本为 `2020-04-07`。

## CLI 报 unknown api 或 not a valid api

1. 用 `aliyun version` 确认本地 CLI 版本，用 `aliyun cas --help` 查看该版本内置的接口清单。确认拼写后，若清单缺少接口，先处理本地元数据问题。服务端文档有这个接口，并不保证旧 CLI 认识它。只加 `--version` 不会更新清单。
2. 优先按[原安装方式更新 CLI](https://help.aliyun.com/zh/cli/install-update-alibaba-cloud-cli)。Homebrew 安装用 `brew upgrade aliyun-cli`。其他安装方式从 3.3.5 起才支持 `aliyun upgrade`，更早版本用官方安装包重新安装。更新后重新确认正在使用的版本和命令路径。
3. 运行 `aliyun cas UploadUserCertificate --help` 检查本地是否能列出参数。已识别时正常调用，无需强制模式。帮助成功只能证明本地识别，授权和上传结果以实际服务端响应为准。

## 不能立即更新时

确需调用清单外的接口时，先核对官方 API、参数与目标端点。[强制调用](https://help.aliyun.com/zh/cli/force-call-apis)使用 `--force` 配合 `--version 2020-04-07`，由调用方核对参数。不要把 `--api-version` 当作等价选项。旧版的 `--force --help` 仍可能走本地帮助并报错，无法判定实际请求能否发出。

上传会写入证书，不用真实上传测试连通性。已有请求可核对实际发送的版本和响应。仅有本地模拟端点收包也不能证明云端上传成功。
