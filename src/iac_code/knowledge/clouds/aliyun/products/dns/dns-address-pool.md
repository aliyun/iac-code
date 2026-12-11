# GTM 地址池：组织一组可调度地址（ALIYUN::DNS::AddressPool）

相关专题：[GTM 访问策略](knowledge://clouds/aliyun/products/dns/dns-access-strategy.md)、[为地址池配置健康检查监控](knowledge://clouds/aliyun/products/dns/dns-monitor-config.md)。

## 何时采用

在**已有 GTM 实例**下把一组同类型地址（IPv4、IPv6 或域名）连同负载均衡策略组织成一个地址池，供访问策略按池引用。本资源不创建 GTM 实例：`InstanceId` 必填且不允许更新，实例 ID 由调用方提供。需要新建实例时先查 [ROS DNS 资源清单](https://help.aliyun.com/zh/ros/dns-resources)确认类型。

## 依赖与前提

- 已有 GTM 实例；地址池类型确定后再填地址，地址值必须与类型匹配。
- 访问策略侧的 `DefaultAddrPoolType` / `FailoverAddrPoolType` 应与本资源的 `Type` 一致，否则池引用与策略声明的类型不匹配。
- 模板校验通过不证明实例库存、账号权限或运行时健康。

## 会改变配置的约束

- **必填骨架**：`InstanceId`、`Name`、`Type`（`IPV4`/`IPV6`/`DOMAIN`）、`LbaStrategy`（`ALL_RR` 返回全部地址 / `RATIO` 按权重返回）、`Addr`（地址列表，1–50 项）。其中 `InstanceId` 与 `Type` 不允许更新，`Name`、`LbaStrategy`、`Addr` 允许更新。
- **地址列表项**：`Addr`（地址值）、`AttributeInfo`（Map，地址属性信息）、`Mode`（`SMART` 智能返回 / `ONLINE` 永远在线 / `OFFLINE` 永远离线）三项必填；`LbaWeight`（权重，`RATIO` 时用于按权重返回）与 `Remark`（备注）可选。列表项内字段均不允许原地更新，调整地址明细前确认 ROS 更新行为。`AttributeInfo` 的键名官方页面未列出，使用前查目标官方 schema。
- **负载均衡策略分两层**：池内地址之间用本资源的 `LbaStrategy` 加 `Addr[].LbaWeight`；池与池之间用访问策略的 `DefaultLbaStrategy` / `FailoverLbaStrategy` 加池引用项的 `LbaWeight`。选 `RATIO` 时要在对应层级提供权重，不要在另一层补。
- **内联健康检查是可选能力且全部不可更新**：`MonitorStatus`（`OPEN`/`CLOSE`/`UNCONFIGURED`）、`ProtocolType`（`HTTP`/`HTTPS`/`PING`/`TCP`）、`Interval`（秒，1–9999999）、`Timeout`（文档标注单位秒，1–9999999）、`EvaluationCount`（将地址标记为不健康前等待每个地址响应的次数，1–9999999）、`IspCityNode`（检测节点列表，1–20 项）、`MonitorExtendInfo`（Map，键随协议不同，官方页面未列出键名）。启用或调整前先规划，避免触发非预期变更。
- **检测节点列表项**：`CityCode`、`IspCode` 均可选且不允许更新；节点代码取值查官方 GTM 文档，页面未给出枚举。
- **需要独立管理监控配置时**：改用 `ALIYUN::DNS::MonitorConfig` 指向本资源输出的地址池 ID。注意两处同名属性的单位与范围不同（监控配置的 `Timeout` 是毫秒、范围 1–10000，`Interval` 1–60 秒，`EvaluationCount` 1–3，节点最多 50 项），不能把内联属性的取值直接搬过去，详见[健康检查监控专题](knowledge://clouds/aliyun/products/dns/dns-monitor-config.md)。
- 只补齐必填、条件必填与用户明确要求的属性，不主动补可选默认值；健康检查按启用意图补充。

## 易错边界

- 列表项地址字段名是 `Addr`（不是 `Address`），`AttributeInfo` 是 Map（不是 JSON 字符串），类型枚举是大写 `IPV4`（部分 GTM API 文档写作 `Ipv4`）。
- 官方示例的参数描述可能沿用 API 风格措辞（如 `Mode` 写作 Normal/Maintenance、负载均衡写作 RoundRobin/Weighted），但属性表与 `AllowedValues`（`SMART`/`ONLINE`/`OFFLINE`、`ALL_RR`/`RATIO`）才是权威取值。
- 不要凭 API/SDK 参数名推断 ROS 层级；未展开的键名先查目标官方 schema。

## 可引用输出与局部写法

输出属性为 `AddrPoolId`（不要臆造 `AddressPoolId`、`PoolId`）。它用于访问策略的 `DefaultAddrPool[].Id` / `FailoverAddrPool[].Id`、监控配置的 `AddrPoolId`，或写入模板 `Outputs`。

```yaml
Resources:
  <地址池逻辑ID>:
    Type: ALIYUN::DNS::AddressPool
    Properties:
      InstanceId: {Ref: <GTM实例ID参数名>}
      Name: <地址池名称>
      Type: <IPV4|IPV6|DOMAIN>
      LbaStrategy: <ALL_RR|RATIO>
      Addr:
        - Addr: <地址值>
          AttributeInfo: <地址属性信息Map>
          Mode: <SMART|ONLINE|OFFLINE>
Outputs:
  <输出名>:
    Value:
      Fn::GetAtt: [<地址池逻辑ID>, AddrPoolId]
```

## 来源

https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-addresspool （英文版：https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-dns-addresspool）
