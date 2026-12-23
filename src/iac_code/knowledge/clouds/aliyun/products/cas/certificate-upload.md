# CAS 已有证书上传与 CLI 排障

将已有 SSL 证书上传至数字证书管理服务，可在[控制台导入](https://help.aliyun.com/zh/ssl-certificate/upload-an-ssl-certificate)，或用阿里云 CLI 调用 [UploadUserCertificate](https://help.aliyun.com/zh/ssl-certificate/developer-reference/api-cas-2020-04-07-uploadusercertificate)（`cas`，`2020-04-07`）。不要把私钥贴进对话、命令行或日志。

## 用命令上传本地 PEM 文件

先运行 `aliyun cas UploadUserCertificate --help` 确认本地 CLI 识别该接口。帮助列出的是 `--Cert`、`--Key` 等 API 参数。`-FILE` 是普通 RPC 模式读取本地文件的后缀，帮助中不单列。以 CLI 3.4.11 上传非国密证书为例：

```bash
aliyun cas UploadUserCertificate --secure \
  --Name my-cert \
  --Cert-FILE ./cert.pem \
  --Key-FILE ./private.key
```

- 国密双证书使用 `--SignCert-FILE`、`--SignPrivateKey-FILE`、`--EncryptCert-FILE`、`--EncryptPrivateKey-FILE` 替换上面的证书和私钥参数。
- 所有上传示例都只传私钥文件路径。命令替换、环境变量展开会把私钥正文放入进程参数，写在脚本中也一样。
- 该接口的私钥参数位于 URL 查询串，POST 也不改变参数位置。HTTPS 保护传输，仍须避免记录完整 URL、调试输出或用真实私钥做 `--dryrun`。

## CLI 报 unknown api 或 not a valid api

1. 用 `aliyun version` 确认本地 CLI 版本，用 `aliyun cas --help` 查看该版本内置的接口清单。确认拼写后，若清单缺少接口，先处理本地元数据问题。服务端文档有这个接口，并不保证旧 CLI 认识它。只加 `--version` 不会更新清单。
2. 优先按[原安装方式更新 CLI](https://help.aliyun.com/zh/cli/install-update-alibaba-cloud-cli)。Homebrew 安装用 `brew upgrade aliyun-cli`。其他安装方式从 3.3.5 起才支持 `aliyun upgrade`，更早版本用官方安装包重新安装。更新后重新确认正在使用的版本和命令路径。
3. 再次检查接口帮助，确认识别后使用上面的文件参数。不能升级或仍不识别时，改用控制台导入。不要用强制模式上传私钥。

指定 API 版本用 `--version 2020-04-07`，CLI 不识别 `--api-version`。[强制调用](https://help.aliyun.com/zh/cli/force-call-apis)要求 `--force` 配合 `--version`，但强制 RPC 不展开 `-FILE`，旧版还可能默认使用明文 HTTP。旧版的 `--force --help` 仍可能走本地帮助并报错，无法判定实际请求能否发出。

上传会写入证书，不用真实上传测试连通性。帮助成功只表示本地已识别接口，模拟端点收包也不能证明云端上传成功。以实际服务端响应和证书 ID 为准。
