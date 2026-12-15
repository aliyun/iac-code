# SAE 资源字段核对与查询入口

本专题属于 [SAE 产品入口](knowledge://clouds/aliyun/products/sae/sae.md)。

## 何时采用

编写或排查 SAE 命名空间模板时，遇到本知识库未覆盖的字段、版本差异、官方摘录截断，或需要确认资源导入支持与标识符属性。

## 核对入口

1. 先使用已核实的官方资料与本产品各专题中的规则；已覆盖的拼写、可选性、约束与输出列表直接采用，不要为确认已知字段再抓取官方页面；摘录未覆盖的字段不要外推到其他资源或部署模式。
2. 核对目标类型的官方资源定义：`ALIYUN::SAE::Namespace` 见[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-namespace)，`DATASOURCE::SAE::Namespace` 见[数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespace)。
3. 仍需当前 schema 时，用 ROS `GetResourceType` 查询目标 `ResourceType`（[官方 API 说明](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getresourcetype)）。资源导入支持与标识符属性另行按 ROS 资源导入官方文档核实。
4. 证据仍不足时，把结论限定为「未确认」，并保留官方查询入口；不要根据字段名相似性推断必填性、允许更新性或输出属性。
5. 名称解析或网络错误在离线运行环境中属常见限制，不代表字段或页面不存在。官方页面抓取失败时，不要反复重试同一 URL，也不改用其他 URL 试探：改用本知识库已核实的规则与可用的官方摘录继续工作，未覆盖字段经 `GetResourceType` 查询或稍后再访问官方入口；期间未确认的结论保持「未确认」，不据抓取失败推断字段不存在。

## 证据边界

- 摘录中的部分取值只能称为常见示例，不能写成完整枚举或校验白名单；以官方 schema 与完整资源定义为准。
- `Fn::GetAtt` 输出必须来自目标资源类型的输出列表；创建资源与数据源的输出不能混用。
- 未确认的导入支持、字段约束或运行结果不得写成已支持、已校验或已部署成功。
