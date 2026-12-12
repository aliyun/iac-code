# 字段查证与重试

返回主入口：[DBS（数据灾备DDR）](knowledge://clouds/aliyun/products/dbs/dbs.md)

`ALIYUN::DBS::Download` 与 `DATASOURCE::DBS::BackupPlan` 的字段、枚举与条件必填以 ROS 官方 schema 为准，按下述顺序查证。

## 查证顺序

1. 先读主入口与对应专题，获取已核实的字段与约束。
2. 属性、枚举或条件必填不确定时，查询 ROS `GetResourceType` 元数据：`aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})`；环境仅提供 `aliyun_api_doc` 时可尝试 `aliyun_api_doc(product="ROS", action="GetResourceType", detail="full")`。工具可用性以环境实际提供的工具列表为准。摘要与官方资源定义正文不一致时，以资源定义正文为准并在交付说明中写明差异。
3. 仍不足时 → `aliyun_doc_search`（ROS 传 category_id=28850）→ `web_fetch` 官方文档（资源定义链接见主入口与各专题）。

## 属性层级

两类资源的属性均为 `Properties` 下的一级平铺字段。遇到未列出的嵌套字段时，先经 ROS `GetResourceType` 核实完整属性路径，区分 Properties、配置对象与列表项，写明所属资源；不得凭字段名或 API/SDK 参数名推断 ROS 层级。

## 失败分类与重试

- 工具未注册于环境可用工具列表：属环境能力边界而非临时故障，不重试，直接走离线回退。
- 工具已提供但调用报「临时不可用」、超时或名称解析失败：短暂等待后对同一调用原样重试一次；仍失败则报告临时故障并回退。
- 不得把临时故障当作 API 不支持，更不得凭记忆虚构 schema、取值、约束或依赖。

## 离线回退

- 以知识库已核实的知识和任务明确给出的约束继续交付。
- 官方摘录未覆盖或中英文表述不一致的字段细节（如 `RefreshOptions` 默认值、`DownloadAddressInfo` 子字段结构）使用前先核实；无法确认时在交付说明中写明，不得臆断，涉及数据删除时按显式保守设置处理。
- `DeleteBackupSetInOss` 默认值已按中文官方资源定义核实为 `false`（删栈不删除 OSS 备份集）；英文站属性表与 `GetResourceType` 摘要写 `true` 属不一致表述，不采信，中英文冲突时以中文官方资源定义为准，核实过程见[迁移下载配置与保护已转存数据](knowledge://clouds/aliyun/products/dbs/dbs-download-migration.md)。
- 任务必需但知识库未覆盖的字段，按上述顺序查证；仍无法确认时同样在交付说明中写明。
