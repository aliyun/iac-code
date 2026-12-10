# 采集 CEN 流量日志并投递日志服务

本专题整理 `ALIYUN::CEN::Flowlog` 的采用时机、依赖、字段约束和引用判断；字段与输出来自官方 ROS 资源说明，摘录不完整处不推断缺失规则。

## 何时采用

- 需要留存、检索或分析 CEN 转发流量（排障、审计、用量观察），并将日志投递到日志服务 SLS 时，为已确定的 CEN 网络对象创建流日志。
- 流日志是观测配置：不建立网络互通，不改变路由转发结果，也不替代路由配置或连通性验证；只需互通、不需要流量记录时不创建流日志，也不主动补齐可选属性。
- 先确认采集对象与日志目的地：`CenId` 必填；如按官方资源定义需要指定转发路由器或连接，再填写对应 ID。`TransitRouterAttachmentId` 可对应 VPC 连接、VPN 连接、VBR 连接、ECR 连接或跨地域连接；具体适用对象和条件必填组合以[官方 ROS 资源说明](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-flowlog)为准。

## 依赖与采集范围

- `CenId`（必填）：流日志所属的 CEN 实例。
- `TransitRouterId`：转发路由器 ID；`TransitRouterAttachmentId`：网络实例连接 ID。两者用于限定采集范围，是不同对象 ID，不能互相替代；与 `CenId` 的完整条件组合以官方资源定义为准，证据不全时不推导额外校验规则。
- 投递目标 `ProjectName` 与 `LogStoreName`：官方摘录说明所选地域已创建 Project/Logstore 时填写其名称；两个属性长度均为 3 到 63 字符。未预建资源时的处理方式、命名规则、地域与权限要求以官方资源定义和日志服务文档为准，不把流日志资源理解为自动创建 SLS 资源。
- 已有 CEN、转发路由器或连接时，通过参数或数据源引用其 ID；需要同栈创建时，先创建对应对象再配置流日志。流日志资源本身不创建 CEN、转发路由器、连接、Project 或 Logstore。

局部引用片段（占位符，属性位于资源 `Properties` 下）：

```json
{
  "CenId": { "Ref": "<CEN 实例来源>" },
  "TransitRouterAttachmentId": { "Ref": "<网络实例连接来源>" }
}
```

## 配置决策

以下均为 `ALIYUN::CEN::Flowlog` 的 `Properties` 属性：

- `FlowLogName`：可选。可为空，否则长度为 1 到 128 字符，且不能以 `http://` 或 `https://` 开头。
- `Description`：可选。填写时长度为 1 到 256 字符；摘录中其余字符规则不完整，需查官方资源定义。
- `Interval`：可选整数，采集日志的时间窗口，单位秒。官方说明的有效值为 `60` 和 `600`，默认值为 `600`；需要更短窗口时才显式配置 60。不要把任意 60 到 600 之间的数值当作有效值，也不要按分钟换算。
- `LogFormatString`：可选，定义流日志字段的字符串。官方格式为 `${Field 1}${Field 2}${Field 3}...{Field n}`；默认格式和完整字段清单需查官方资源定义。
- `ProjectName`、`LogStoreName`：SLS 项目与 Logstore 名称，长度均为 3 到 63 字符；是名称字段，不要填成日志服务实例、VPC 或 CEN 的 ID。
- `Tags`：可选标签列表，最多 20 项，是否启用按业务要求决定。

可用输出属性（`Fn::GetAtt`）：`CenId`、`CreateTime`、`Description`、`FlowLogId`、`FlowLogName`、`FlowLogVersion`、`Interval`、`LogFormatString`、`LogStoreName`、`ProjectName`、`Tags`、`TransitRouterAttachmentId`、`TransitRouterId`。输出只能使用这些官方声明属性。

## 复用已有资源还是同栈创建

- CEN、转发路由器或连接为已有资源时，用无默认值参数承接用户提供的 ID，并在流日志属性中以 `Ref` 引用该参数；需要枚举已有 CEN 实例时，见[查找并复用已有云企业网实例](knowledge://clouds/aliyun/products/cen/lookup-cen-instances.md)。
- CEN 实例为同栈资源时，可用 `Ref` 引用其逻辑 ID 建立依赖；转发路由器 ID、连接 ID 等其他官方输出用 `Fn::GetAtt` 获取，规则见[已有资源与同栈新建选择](knowledge://clouds/aliyun/products/cen/resource-selection.md)。

## 易错边界

- 采集范围填错对象层级会把流日志挂到错误对象上；`CenId`、`TransitRouterId`、`TransitRouterAttachmentId` 不可互相替代。
- 默认 `Interval` 为 600 秒；未显式配置不等于秒级采集，也不要把它当作路由发布间隔或日志查询时间范围。
- 复用与预建 SLS 资源是两种决策：复用时名称须与所选地域的现有资源对应；未预建时的创建前提不能离线推断。
- 流日志投递依赖 SLS 的地域匹配、配额与权限；离线模板核对只能确认字段、引用与 JSON 结构，不能证明投递链路可用。
- 官方摘录未给出的默认值或完整枚举，不要写成校验白名单，需查询完整 schema。

## 官方来源

- `ALIYUN::CEN::Flowlog`：[官方 ROS 资源说明](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-flowlog)
- 产品背景：[什么是云企业网](https://help.aliyun.com/zh/cen/product-overview/what-is-cen)
