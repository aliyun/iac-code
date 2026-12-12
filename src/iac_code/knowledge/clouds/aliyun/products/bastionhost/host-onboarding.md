# 主机纳管与实例依赖（ALIYUN::BastionHost::Host）

返回产品入口：[堡垒机（BastionHost）](knowledge://clouds/aliyun/products/bastionhost/bastionhost.md)。实例版本、规格与订阅条件见[实例选型与订阅条件](knowledge://clouds/aliyun/products/bastionhost/instance-selection.md)。

## 何时采用与依赖

`ALIYUN::BastionHost::Host` 在指定堡垒机实例下创建主机记录，将主机纳入纳管；输出属性 `HostId`。依赖方向 Host → Instance：`InstanceId`（String，必填）是堡垒机实例 ID，不是 ECS 实例 ID。两种来源：

1. 同栈创建实例：先声明 `Instance` 资源，在 `Host.Properties.InstanceId` 中引用其实例输出，已核实写法为 `{"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}`（`InstanceId` 是官方列出的 Instance 输出属性）。引用即建立隐式依赖，实例先于主机创建，无需额外 `DependsOn`；仅当顺序无法用引用表达时才用 `DependsOn`。`{"Ref": "<实例逻辑ID>"}` 也能引用已声明资源并建立依赖，但本资源 `Ref` 的返回值未在官方属性摘要中列出，改用 `Ref` 取实例 ID 前先以官方 schema/文档确认。
2. 复用已有实例：由已声明参数传入实例 ID；实例 ID 可调用 `DescribeInstances` 接口查询。

最短局部片段（尖括号为占位符，非完整模板）：

```json
"<主机逻辑ID>": {
  "Type": "ALIYUN::BastionHost::Host",
  "Properties": {
    "InstanceId": { "Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"] },
    "<其余必填属性>": "<值或参数引用>"
  }
}
```

标识类输出均经 `Fn::GetAtt` 获取：`Instance` → `InstanceId`、`Host` → `HostId`，可写入 `Outputs`；`Fn::GetAtt` 只能取已声明资源的合法输出属性，不能以参数或伪参数为目标。

输出引用的最短局部写法（占位符，非完整模板）：

```json
"Outputs": {
  "<实例标识输出名>": { "Value": { "Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"] } },
  "<主机标识输出名>": { "Value": { "Fn::GetAtt": ["<主机逻辑ID>", "HostId"] } }
}
```

## 字段选择

必填属性（均为该资源 Properties 下的直接属性）：

- `InstanceId`：所属堡垒机实例 ID，见上文依赖。
- `HostName`：主机名称，最长 128 字符。
- `ActiveAddressType`：主机端点类型，允许值 Private（内网端点）、Public（公网端点）。
- `OSType`：操作系统，允许值 Linux、Windows。
- `Source`：主机来源，允许值 Ecs、Local、Rds；官方描述仅展开 Local（本地/线下主机）与 Ecs（ECS 实例），Rds 在枚举内但说明未展开，适用条件查官方文档确认。

可选与条件必填属性：

- `Comment`：主机描述，最长 500 字符。
- `HostPrivateAddress` / `HostPublicAddress`：内网/公网端点，可填域名或 IP；与 `ActiveAddressType` 的对应关系及条件必填注记在官方摘录中不完整，使用前以官方 schema 确认。
- `InstanceRegionId`：ECS 实例或专属集群主机所在地域 ID；官方注明特定导入场景条件必填（触发条件文本截断），涉及相应场景先查官方 schema。
- `SourceInstanceId`：ECS 实例或专属集群主机的 ID；官方注明随 `Source` 取值条件必填（触发枚举文本截断），使用前以官方 schema 确认。

## 易错边界

- 实例语义区分：`InstanceId` 是堡垒机实例 ID；被纳管的 ECS 实例或专属集群主机的 ID 对应 `SourceInstanceId`，其所在地域对应 `InstanceRegionId`，勿混用。
- 枚举大小写敏感：写 `Ecs` 而非 `ECS`；`Private`/`Public`、`Linux`/`Windows` 同理。
- 静态校验：`Host.InstanceId` 的引用表达式实际指向已声明的实例资源或参数，依赖成立；条件必填字段在触发条件满足时按官方条件补齐；截断注记未确认前不臆造取值。
- 属性层级与取值以 ROS 资源 schema 为准，不凭字段名或 API/SDK 参数推断；摘录截断处先经 ROS `GetResourceType` 或官方资源文档确认后再采用。

属性完整定义、条件注记全文与可运行示例以[官方 ROS Host 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bastionhost-host#concept-b0f2903)为准。
