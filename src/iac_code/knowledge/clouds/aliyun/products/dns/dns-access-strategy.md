# ALIYUN::DNS::AccessStrategy（GTM 访问策略）

返回主文档：[云解析 DNS（公网权威解析）](knowledge://clouds/aliyun/products/dns/dns.md)。

`ALIYUN::DNS::AccessStrategy` 在 GTM 实例下创建一条访问策略：按访问来源线路选择默认地址池，并可在默认池不可用时切换到故障转移地址池。适用条件：已有 GTM 实例；`Properties.InstanceId` 官方描述为“DNS 实例的 ID”，必填且不允许更新，应与其引用地址池的 `InstanceId` 为同一 GTM 实例，本资源不创建实例。本页只覆盖模板生成与离线校验，不验证实例库存、权限或运行时健康。

## Properties 属性

| 属性 | 类型 | 必须 | 允许更新 | 约束 |
| --- | --- | --- | --- | --- |
| `DefaultAddrPool` | List | 是 | 是 | 默认地址池引用列表，长度 1–100；列表项见下。 |
| `DefaultAddrPoolType` | String | 是 | 否 | `IPV4`、`IPV6`、`DOMAIN`。 |
| `DefaultMinAvailableAddrNum` | Integer | 是 | 是 | 默认地址池最小可用地址数量，范围 1–400。 |
| `InstanceId` | String | 是 | 否 | 实例 ID（GTM 实例）。 |
| `StrategyMode` | String | 是 | 否 | `GEO`（基于地理位置）、`LATENCY`（基于访问延时）。 |
| `StrategyName` | String | 是 | 是 | 访问策略名称。 |
| `AccessMode` | String | 否 | 是 | 访问模式；官方约束列为“无”，未列出允许值，设置前查询目标官方 schema。 |
| `DefaultLatencyOptimization` | String | 否 | 是 | 默认地址池延迟优化开关：`OPEN`（开启）、`CLOSE`（关闭）。 |
| `DefaultLbaStrategy` | String | 否 | 是 | 默认地址池负载均衡策略：`ALL_RR`（返回全部地址）、`RATIO`（按权重返回地址）。 |
| `DefaultMaxReturnAddrNum` | Integer | 否 | 是 | 默认地址池最大返回地址数量，范围 1–8。 |
| `FailoverAddrPool` | List | 否 | 是 | 故障转移地址池引用列表，长度 1–100；列表项结构同 `DefaultAddrPool`。 |
| `FailoverAddrPoolType` | String | 否 | 是 | `IPV4`、`IPV6`、`DOMAIN`。 |
| `FailoverLatencyOptimization` | String | 否 | 是 | 故障转移地址池延迟优化开关：`OPEN`、`CLOSE`。 |
| `FailoverLbaStrategy` | String | 否 | 是 | `ALL_RR`、`RATIO`。 |
| `FailoverMaxReturnAddrNum` | Integer | 否 | 是 | 故障转移地址池最大返回地址数量，范围 1–8。 |
| `FailoverMinAvailableAddrNum` | Integer | 否 | 是 | 故障转移地址池最小可用地址数量，范围 1–400。 |
| `Lines` | List | 否 | 是 | 访问策略的线路，实时 ROS schema 定义为字符串列表。具体线路代码按目标实例支持的线路确认。 |

## Properties.DefaultAddrPool / Properties.FailoverAddrPool 列表项

外层为列表，每个对象包含以下字段：

```json
{"LbaWeight": 1, "Id": "<地址池ID>"}
```

| 属性 | 类型 | 必须 | 允许更新 | 说明 |
| --- | --- | --- | --- | --- |
| `Id` | String | 否 | 否 | 地址池的 ID；引用地址池时提供，可用 `Fn::GetAtt` 取 `ALIYUN::DNS::AddressPool` 的 `AddrPoolId`。 |
| `LbaWeight` | Integer | 否 | 否 | 地址池的负载均衡权重；负载均衡策略为 `RATIO` 时用于按权重返回。 |

子属性表将 `Id`、`LbaWeight` 均标为可选；但要使池引用生效，`Id` 需指向真实地址池。

## 条件与配套约束

- 必填集：`DefaultAddrPool`、`DefaultAddrPoolType`、`DefaultMinAvailableAddrNum`、`InstanceId`、`StrategyMode`、`StrategyName`；最小场景也必须提供 `DefaultMinAvailableAddrNum`（1–400）。
- `DefaultAddrPoolType` 应与所引用地址池的 `Type` 一致；`FailoverAddrPoolType` 同理。
- 故障切换为可选能力：`FailoverAddrPool`、`FailoverAddrPoolType`、`FailoverMinAvailableAddrNum` 在 ROS 文档中均标为可选，未给出显式条件必填规则；启用故障切换时三者成套配置，取值约束与默认池对应项一致。存疑时查询目标官方 schema。
- `StrategyMode`、`DefaultAddrPoolType`、`InstanceId` 不允许更新；其余 Properties 属性允许更新，但列表项内字段不允许原地更新，修改前确认 ROS 更新行为。
- `AccessMode` 的取值及 `Lines` 支持的线路代码以目标实例为准。
- 仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值。

## 可引用输出

`Fn::GetAtt` 取 `StrategyId`（访问策略的 ID），可写入模板 `Outputs`；不要按资源类型名臆造 `AccessStrategyId` 等属性名。

## 来源

https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-accessstrategy （英文版：https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-dns-accessstrategy）
