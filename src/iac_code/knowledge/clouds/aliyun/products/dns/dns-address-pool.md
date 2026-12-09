# ALIYUN::DNS::AddressPool（GTM 地址池）

返回主文档：[云解析 DNS（公网权威解析）](knowledge://clouds/aliyun/products/dns/dns.md)。

`ALIYUN::DNS::AddressPool` 在全局流量管理（GTM）实例下创建一个地址池：一组同类型地址（IPv4、IPv6 或域名）加负载均衡策略，供访问策略 `ALIYUN::DNS::AccessStrategy` 通过地址池 ID 引用。适用条件：已有 GTM 实例；`Properties.InstanceId` 为 GTM 实例的 ID，必填且不允许更新，本资源不创建实例。本页只覆盖模板生成与离线校验，不验证实例库存、权限或运行时健康。

## Properties 属性

| 属性 | 类型 | 必须 | 允许更新 | 约束 |
| --- | --- | --- | --- | --- |
| `Addr` | List | 是 | 是 | 地址列表，长度 1–50；列表项见下。 |
| `InstanceId` | String | 是 | 否 | GTM 实例的 ID。 |
| `LbaStrategy` | String | 是 | 是 | `ALL_RR`（返回全部地址）、`RATIO`（按权重返回地址）。 |
| `Name` | String | 是 | 是 | 地址池名称。 |
| `Type` | String | 是 | 否 | `IPV4`（IPv4 地址）、`IPV6`（IPv6 地址）、`DOMAIN`（域名）。 |
| `EvaluationCount` | Integer | 否 | 否 | 将地址标记为不健康前等待每个地址响应的次数，范围 1–9999999。 |
| `Interval` | Integer | 否 | 否 | 两次连续健康检查的间隔，单位秒，范围 1–9999999。 |
| `IspCityNode` | List | 否 | 否 | ISP 城市检测节点列表，长度 1–20；列表项见下。 |
| `MonitorExtendInfo` | Map | 否 | 否 | 健康检查扩展信息，属性类型为对象。字段按协议查实时 ROS schema 描述，例如 HTTP 或 TCP 检查可指定 `port`。 |
| `MonitorStatus` | String | 否 | 否 | 实时 ROS schema 允许 `OPEN`（开启并校验健康检查配置）和 `CLOSE`（关闭，默认行为）。 |
| `ProtocolType` | String | 否 | 否 | 健康检查协议：`HTTP`、`HTTPS`、`PING`、`TCP`。 |
| `Timeout` | Integer | 否 | 否 | 健康检查超时时间，单位秒，范围 1–9999999。 |

## Properties.Addr 列表项

| 属性 | 类型 | 必须 | 允许更新 | 约束 |
| --- | --- | --- | --- | --- |
| `Addr` | String | 是 | 否 | 地址值（与地址池 `Type` 对应的 IP 或域名）。 |
| `AttributeInfo` | Map | 是 | 否 | 地址的属性信息；官方页面未列出键名，使用前查询目标官方 schema，勿凭 API 参数推断。 |
| `Mode` | String | 是 | 否 | `SMART`（智能返回）、`ONLINE`（永远在线）、`OFFLINE`（永远离线）。 |
| `LbaWeight` | Integer | 否 | 否 | 地址的权重；`LbaStrategy` 为 `RATIO` 时用于按权重返回。 |
| `Remark` | String | 否 | 否 | 地址备注。 |

注意：列表项的地址字段名是 `Addr`（不是 `Address`），`AttributeInfo` 类型是 Map（不是 JSON 字符串），枚举为大写 `IPV4`/`IPV6`/`DOMAIN`；与部分 GTM API 文档中的 `Address`、JSON 字符串、`Ipv4` 写法不同，不要按 API/SDK 参数推断 ROS 层级。官方示例参数描述可能沿用 API 风格措辞（如 Mode 描述写作 Normal/Maintenance），但属性表与 `AllowedValues`（`SMART`/`ONLINE`/`OFFLINE`）才是权威取值。

## Properties.IspCityNode 列表项

| 属性 | 类型 | 必须 | 允许更新 | 说明 |
| --- | --- | --- | --- | --- |
| `CityCode` | String | 否 | 否 | 城市代码。 |
| `IspCode` | String | 否 | 否 | ISP 代码。 |

检测节点代码取值查询官方 GTM 文档；页面未给出枚举。

## 使用注意

- 健康检查相关属性（`MonitorStatus`、`ProtocolType`、`Interval`、`Timeout`、`EvaluationCount`、`IspCityNode`、`MonitorExtendInfo`）均为可选且不允许更新；启用或调整前先规划，避免触发非预期变更。
- `InstanceId`、`Type` 与各列表项内字段均不允许原地更新；地址池类型确定后再填写地址，修改前确认 ROS 更新行为。
- 仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；健康检查等可选能力按用户启用意图补充。
- 地址池被访问策略引用时，策略侧 `DefaultAddrPoolType` / `FailoverAddrPoolType` 应与本资源 `Type` 一致。

## 可引用输出

`Fn::GetAtt` 取 `AddrPoolId`（地址池的 ID）；不要按资源类型名臆造 `AddressPoolId`、`PoolId` 等属性名。用于 `ALIYUN::DNS::AccessStrategy` 的 `Properties.DefaultAddrPool[].Id`、`Properties.FailoverAddrPool[].Id` 引用，或写入模板 `Outputs`。

## 来源

https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-addresspool （英文版：https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-dns-addresspool）
