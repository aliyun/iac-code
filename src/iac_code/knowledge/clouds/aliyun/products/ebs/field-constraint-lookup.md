# 核对字段约束与查询入口

返回[块存储 EBS](knowledge://clouds/aliyun/products/ebs/ebs.md)。

说明 EBS 产品页与专题的字段证据边界与查询入口。本组页面的字段约束依据官方资源文档与官方 GetResourceType 属性摘要整理。

## 查询顺序

1. 先读[块存储 EBS](knowledge://clouds/aliyun/products/ebs/ebs.md)与对应专题，确定资源用途、依赖与适用条件。
2. 字段约束、必填/条件必填、枚举与嵌套层级：查目标资源类型的官方 schema（ROS `GetResourceType` 或官方资源文档）。
3. 操作流程与状态前提：查 EBS 用户指南（如[云盘容灾概述](https://help.aliyun.com/zh/ecs/user-guide/overview-8/)）。

优先使用当前可用的官方入口（文档或 ROS 资源 schema 查询）；环境只提供部分入口时，选用可用入口核对，不调用不存在的工具。

## 证据边界

- 官方摘要被截断的描述或枚举不能据摘录推断完整约束；未覆盖字段以官方完整定义为准。
- 来源 URL 仅记录出处；离线环境下可按已确认的离线资料继续，不需要联网抓取。
- 元数据或文档检索暂时不可用时，换用可用的官方入口核对；仍不可用时按未确认处理，不代表资源或字段不支持。
- 不得凭失败结果、字段名或 API/SDK 参数推断 ROS 属性层级。

## 使用前需确认的未确认项

`PaymentType` 枚举与默认值、`Period` 条件必填的确切字段名与联动、`Description` 完整开头限制、`DiskReplicaPairName` 其余字符集、`Tags` 列表项结构、`Ref` 返回值、`RefreshOptions` 的 `Always` 语义与默认值。
