# 采集转发路由器流量日志

返回产品入口：[云企业网 CEN](knowledge://clouds/aliyun/products/cen/cen.md)。

本页说明 [`ALIYUN::CEN::Flowlog`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cen-flowlog) 的用途、采集范围、日志服务对接与命名/窗口约束，用于流量审计与互通问题排查。流日志只记录流量，不改变转发行为。

## 能力与资源依赖

- `Properties.CenId` 必填（字符串），指向已有或同栈的 CEN 实例；同栈新建时用 `Ref` 指向 `ALIYUN::CEN::CenInstance`。
- 采集范围按对象在两级中选择，条件规则来自官方资源页：
  - 转发路由器实例级：填 `Properties.TransitRouterId`，此时 `Properties.TransitRouterAttachmentId` 不填值。
  - 连接级：填 `Properties.TransitRouterAttachmentId`，取值为 VPC 连接、VPN 连接、VBR 连接、ECR 连接或跨地域连接的 ID；必须用连接（attachment）ID，不能用 VPC ID 或转发路由器 ID 代替。
- 日志落盘依赖日志服务 SLS 的 project 与 Logstore，通过名称引用：`Properties.ProjectName`、`Properties.LogStoreName`。所选地域已有同名对象时填其名称即复用；没有时填新名称，系统自动创建。复用已有 SLS 资源时不在 CEN 模板里重复声明 SLS 资源。采集对象与日志库须按同一地域规划，复用前确认对象位于目标地域；若同栈声明了日志服务资源，先核对其 `Ref` 或输出返回的是名称还是 ID，再决定连线方式。

## 操作决策

- **捕获窗口**：`Properties.Interval` 为整数，取值 `60` 或 `600`（秒），默认 `600`；即使由 `Number` 参数传入也只能取这两个值。按审计粒度需求选择，窗口越短记录越细、数据量越大；需求明确指定窗口值时，即使等于服务默认值也显式写入，不依赖隐式默认。
- **记录字段**：`Properties.LogFormatString` 以 `${字段1}${字段2}…${字段n}` 形式定义流日志包含的字段；不配置时包含全部字段；配置时必须以 `${srcaddr}${dstaddr}${bytes}` 开头，这三个字段必选。需要缩减存储时按需求裁剪后续字段，不能省去这三个开头字段，也不要凭 API 参数名臆造字段。
- **Project/Logstore 命名**：名称均为 3～63 个字符，以小写字母或数字开头和结尾。Project 名称全局唯一，仅含小写字母、数字、连字符（-），创建后不可改名；Logstore 名称在所属 Project 内唯一，可含小写字母、数字、连字符与下划线（_）。
- **名称与标注**：`Properties.FlowLogName` 可为空或 1～128 个字符；`Properties.Description` 若填写须为 1～256 个字符；两者均不能以 `http://` 或 `https://` 开头；`Properties.Tags` 最多 20 项。这些是写入前的合法性约束，超限会在部署阶段失败。
- **输出取用**：可输出 `FlowLogId` 作为流日志标识，并回显 `CenId`、`Interval`、`ProjectName`、`LogStoreName`、`TransitRouterId`、`TransitRouterAttachmentId`、`FlowLogVersion`、`CreateTime` 等配置；排查时用这些回显值确认实际生效的采集范围与窗口，不要取未在输出列表中的字段。

最短局部片段（占位符，转发路由器级捕获）：

```json
{
  "Type": "ALIYUN::CEN::Flowlog",
  "Properties": {
    "CenId": { "Ref": "<CEN 实例参数>" },
    "TransitRouterId": { "Ref": "<转发路由器参数>" },
    "ProjectName": { "Ref": "<Project 名称参数>" },
    "LogStoreName": { "Ref": "<Logstore 名称参数>" }
  }
}
```

## 更新边界

按官方「允许更新」列：`CenId`、`TransitRouterId`、`TransitRouterAttachmentId`、`ProjectName`、`LogStoreName`、`LogFormatString` 均不允许更新，调整捕获范围、投递目标或日志格式需重建资源；`FlowLogName`、`Description`、`Interval`、`Tags` 允许更新。

## 易错边界

- 流日志的连接 ID 与路由关联/传播使用的是同一类 attachment ID，不要填 VPC ID 或转发路由器 ID；对象关系见[打通地域内 VPC 互通](knowledge://clouds/aliyun/products/cen/transit-router-networking.md)。
- 捕获不到流量时，先核对捕获范围字段是否指向正确对象、投递 Project/Logstore 是否在所选地域、`LogFormatString` 是否含必需字段；自动创建 Project/Logstore 时，命名不合规或名称冲突会导致创建失败。
- 流日志负责捕获与投递，数据存储在指定 Logstore，检索分析在日志服务侧进行，ROS 输出不返回流量数据。采集到日志不代表转发正常，日志为空也不能直接判定丢包；需结合路由表关联与传播关系判断，见[规划互通、隔离与引流](knowledge://clouds/aliyun/products/cen/route-control.md)。
- 日志服务侧的开通状态、权限、存储配额与费用属于部署前检查项；离线核对只能核对长度与字符约束，不能证明地域内名称可用、配额充足或日志实际投递成功。
- 跨地域采集需逐地域核对采集对象与日志库归属，不能从单地域结论类推。
