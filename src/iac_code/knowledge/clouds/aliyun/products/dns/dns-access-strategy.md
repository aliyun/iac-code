# GTM 访问策略：按来源选池与故障切换（ALIYUN::DNS::AccessStrategy）

相关专题：[GTM 地址池](knowledge://clouds/aliyun/products/dns/dns-address-pool.md)、[为地址池配置健康检查监控](knowledge://clouds/aliyun/products/dns/dns-monitor-config.md)。

## 何时采用

在已有 GTM 实例下新增一条访问策略：按访问来源线路选择默认地址池，并可在默认池不可用时切换到故障转移地址池。`InstanceId` 官方描述为“DNS 实例的 ID”，必填且不允许更新，应与其引用地址池的 `InstanceId` 为同一 GTM 实例；本资源不创建实例，也不创建地址池。

## 依赖与前提

- 已有 GTM 实例，以及可被引用的地址池（同栈新建或账号中已存在）。
- 池引用项的 `Id` 需指向真实地址池：同栈用 `Fn::GetAtt` 取 `ALIYUN::DNS::AddressPool` 的 `AddrPoolId`，已有池则传入其 ID。
- 策略引用的池、被健康检查监控的池应是同一个地址池，否则可用性判定与调度对象不一致，见[健康检查监控专题](knowledge://clouds/aliyun/products/dns/dns-monitor-config.md)。

## 会改变配置的约束

- **必填集**：`InstanceId`、`StrategyName`、`StrategyMode`（`GEO` 基于地理位置 / `LATENCY` 基于访问延时）、`DefaultAddrPoolType`（`IPV4`/`IPV6`/`DOMAIN`）、`DefaultMinAvailableAddrNum`（整数 1–400）、`DefaultAddrPool`（池引用列表，1–100 项）。最小场景也必须提供 `DefaultMinAvailableAddrNum`。
- **类型必须与池一致**：`DefaultAddrPoolType` 与所引用地址池的 `Type` 一致；`FailoverAddrPoolType` 同理。
- **故障切换是可选能力，但要成套**：`FailoverAddrPool`（1–100 项）、`FailoverAddrPoolType`、`FailoverMinAvailableAddrNum`（1–400）在文档中均标为可选，未给出显式条件必填规则；启用故障切换时三者成套配置，约束与默认池对应项一致，存疑时查目标官方 schema。
- **池间负载均衡与返回数量**：`DefaultLbaStrategy` / `FailoverLbaStrategy`（`ALL_RR`/`RATIO`），选 `RATIO` 时在池引用项写 `LbaWeight`；`DefaultMaxReturnAddrNum` / `FailoverMaxReturnAddrNum` 范围 1–8；`DefaultLatencyOptimization` / `FailoverLatencyOptimization` 为延迟优化开关（`OPEN`/`CLOSE`）。
- **更新行为分层**：`StrategyMode`、`DefaultAddrPoolType`、`InstanceId` 不允许更新；其余 Properties 属性允许更新，但池引用列表项内字段不允许原地更新。改调度模式或池类型意味着重建策略，改权重/最小可用数才是原地调整。
- **未展开的字段**：`AccessMode`（官方约束列为“无”，未列出允许值）与 `Lines`（线路列表，未给出列表项结构与允许值）使用前查目标官方 schema，不凭 API/SDK 参数推断 ROS 层级；无法确认时说明。
- 只补齐必填、条件必填与用户明确要求的属性，不主动补可选默认值。

## 池引用列表项

`DefaultAddrPool` / `FailoverAddrPool` 的官方语法是对象列表：

```json
{"LbaWeight": <Integer>, "Id": "<String>"}
```

`Id`（地址池 ID）与 `LbaWeight`（池的负载均衡权重，`RATIO` 时使用）在子属性表中均标为可选且不允许更新；但要使池引用生效，`Id` 必须指向真实地址池。

## 可引用输出与局部写法

输出属性为 `StrategyId`（不要臆造 `AccessStrategyId`）。

```yaml
Resources:
  <访问策略逻辑ID>:
    Type: ALIYUN::DNS::AccessStrategy
    Properties:
      InstanceId: {Ref: <GTM实例ID参数名>}
      StrategyName: <策略名称>
      StrategyMode: <GEO|LATENCY>
      DefaultAddrPoolType: <与所引用地址池Type一致>
      DefaultMinAvailableAddrNum: <整数，1–400>
      DefaultAddrPool:
        - Id: {Fn::GetAtt: [<地址池逻辑ID>, AddrPoolId]}
Outputs:
  <输出名>:
    Value:
      Fn::GetAtt: [<访问策略逻辑ID>, StrategyId]
```

## 来源

https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-accessstrategy （英文版：https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-dns-accessstrategy）
