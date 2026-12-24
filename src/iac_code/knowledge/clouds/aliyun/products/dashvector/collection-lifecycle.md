# DashVector 集合初始化与读写检查

以下为单个稠密向量字段的 HTTP 接口。使用目标集群的 HTTPS Endpoint，凭据由服务端注入请求头 `dashvector-auth-token`，请求体用 JSON。

## 创建或复用 Collection

- 新建集合用 `POST /v1/collections`，请求体包含 `name` 和 `dimension`。维度取实际嵌入向量的长度，度量方式 `metric` 与检索方案一致。
- 普通文档字段支持 [Schema Free](https://help.aliyun.com/zh/document_detail/2510228.html)，无需逐个预定义。若预定义，创建请求与描述结果中的 `fields_schema` 都是字段名到类型字符串的映射，例如 `{"category":"STRING"}`。空映射表示没有预定义字段，仍可写入文档属性。
- 用 `GET /v1/collections/{name}` 描述集合。先查后建时，仅明确不存在（`code=-2021`）才创建。若创建返回已存在（`code=-2025`），回查同名集合，不覆盖原数据。
- 新建或复用都要核对描述结果。确认 `output.status` 为 `SERVING`，`output.dimension`、度量方式和所需字段兼容后再写入。未就绪可限时轮询，超时或维度不符时停止并说明原因。

[创建集合](https://help.aliyun.com/zh/document_detail/2510281.html) · [查询状态与结构](https://help.aliyun.com/zh/document_detail/2510294.html)

## 写入与检索

- 每步同时检查 HTTP 响应和业务码。顶层 `code=0` 才表示请求成功。除上述明确的分支外，遇到异常、非零码或缺失结果时停止并报告，保留可用的 `request_id`，不要捕获异常后继续。
- 插入或更新用 `POST /v1/collections/{name}/docs/upsert`，请求体的 `docs` 为文档数组。先检查 `output` 是列表且长度等于提交的文档数，再核对 `output` 中每条结果的 `code=0` 和文档 ID。非空写入收到空列表时，单靠遍历会误报成功。部分失败时指出失败项。
- 相似性检索用 `POST /v1/collections/{name}/query`，使用同一向量空间的 `vector`，按需设置 `topk`。要返回全部文档属性就省略 `output_fields`，只取部分时传具体字段名列表。成功后读取 `output` 中的 `id`、`score` 和 `fields`，空列表表示没有命中。

[状态码](https://help.aliyun.com/zh/document_detail/2510266.html) · [写入](https://help.aliyun.com/zh/document_detail/2510320.html) · [检索](https://help.aliyun.com/zh/document_detail/2510319.html)
