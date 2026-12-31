# ACK Job 写入 Secret 与发布配置

## 先确定是否允许更新

- 默认只创建 Secret。POST 返回 409 时先确认是否同名已存在，没有明确授权就停止，不覆盖旧对象。服务账号拥有更新权限不代表用户允许覆盖。
- 允许更新时，读取目标命名空间下的同名对象并核实归属。PUT 应携带当前 `metadata.resourceVersion`。发生版本冲突时重新核对，禁止强制覆盖。不可变的 Secret 不能原地修改数据，不要擅自删掉重建。

## 写入成功后才发布

- 每次请求都检查传输退出码和对应操作预期的 HTTP 成功状态。curl 默认收到 403、422 或 5xx 也可能退出 0。只打印状态码或仅用 `set -e` 不能阻止误发布。创建冲突转更新时必须单独检查更新请求。
- 发布前读回目标 Secret，核对命名空间、名称和写入内容。例如比对 `tls.crt` 解码后的证书与待发布证书的指纹。避免把完整 Secret、私钥或令牌写入日志。
- 请求失败、超时、状态不明或内容不符时，保留原文件，不触发下游发布，Job 脚本非零退出。超时后先读回确认实际状态，避免盲目重试。
- 核对通过后再替换共享卷文件。存储支持原子替换时可先在同一目录写临时文件再重命名。更换文件失败也要报告失败，并说明 Secret 是否已经更新，不假设两处写入能一起回滚。

参考 [Secret API](https://kubernetes.io/docs/reference/kubernetes-api/config-and-storage-resources/secret-v1/)、[Kubernetes 更新冲突](https://kubernetes.io/docs/reference/using-api/api-concepts/#updates-to-existing-resources)、[不可变 Secret](https://kubernetes.io/docs/concepts/configuration/secret/#immutable-secrets) 与 [curl HTTP 响应码](https://everything.curl.dev/http/response.html)。
