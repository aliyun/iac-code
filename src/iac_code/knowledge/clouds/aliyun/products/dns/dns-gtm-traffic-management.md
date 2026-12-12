# 全局流量管理地址池与访问策略

返回主入口：[阿里云云解析 DNS 产品指南](knowledge://clouds/aliyun/products/dns/dns.md)。

本专题覆盖 `ALIYUN::DNS::AddressPool` 与 `ALIYUN::DNS::AccessStrategy`：地址池在已有 GTM 实例下组织一组同类型地址并配置负载均衡，访问策略为同一实例选择默认地址池并可选故障转移池。两类资源都不创建 GTM 实例；完整属性表、嵌套字段与实时允许值以官方 ROS 资源 schema 为准。

## 何时采用

- 需要多地址负载均衡、按访问来源或访问延时调度、默认池不可用时切换备用池时采用。
- 需要把已确认的故障地址池在模板中预先登记为容灾预案时，使用 `ALIYUN::DNS::RecoveryPlan`，见[容灾预案预先登记](knowledge://clouds/aliyun/products/dns/dns-recovery-plan.md)；访问策略的 `FailoverAddrPool` 是策略内故障转移池配置，与新增容灾预案用途不同。
- 只添加普通公网解析记录时不需要这两个资源，普通记录用 `ALIYUN::DNS::DomainRecord`。
- 需要新建 GTM 实例时，先查官方 DNS/GTM 资源清单确认资源类型；不要把 `ALIYUN::DNS::Instance` 或 API 名称当作 GTM 实例创建资源。

## 资源依赖

- 两类资源的 `Properties.InstanceId` 必须指向同一个已有 GTM 实例；该属性必填且不允许更新，资源本身不创建实例。使用不同实例 ID 会导致策略无法正确引用地址池。
- 同栈创建时先声明 `ALIYUN::DNS::AddressPool`；访问策略的 `DefaultAddrPool[].Id` 或 `FailoverAddrPool[].Id` 用 `Fn::GetAtt` 取地址池的 `AddrPoolId`。
- 复用已有地址池时，使用已确认的地址池 ID；不要把地址池名称当作 ID。
- 策略侧 `DefaultAddrPoolType`/`FailoverAddrPoolType` 必须与被引用地址池的 `Type` 一致；类型不一致是配置错误，不要靠更换输出属性名规避。

## 地址池配置决策

`ALIYUN::DNS::AddressPool` 必填 `InstanceId`、`Name`、`Type`、`LbaStrategy`、`Addr`。

- `Type` 取 `IPV4`、`IPV6` 或 `DOMAIN`，决定地址池内地址类型；该属性不允许原地更新，先确定地址类型再填写地址。
- `LbaStrategy` 取 `ALL_RR` 或 `RATIO`：前者返回全部地址，后者按权重返回。选择 `RATIO` 时，在地址列表项的 `LbaWeight` 提供地址权重。
- `Addr` 是列表，长度 1–50；列表项的地址字段名也是 `Addr`，不是部分 API 文档中的 `Address`。列表项还包含 `AttributeInfo`（Map，不是 JSON 字符串）与 `Mode`（取 `SMART`、`ONLINE`、`OFFLINE`）。
- 健康检查是可选能力，相关属性包括 `MonitorStatus`（`OPEN` 开启并校验健康检查配置、`CLOSE` 关闭）、`ProtocolType`（`HTTP`、`HTTPS`、`PING`、`TCP`）、`Interval`、`Timeout`、`EvaluationCount`、`IspCityNode`、`MonitorExtendInfo`，且均不允许更新；仅在明确启用健康检查时配置，检测节点代码等细节查询官方 GTM 文档。
- 输出属性是 `AddrPoolId`，不要写成 `AddressPoolId` 或 `PoolId`。

依据：[ALIYUN::DNS::AddressPool](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-addresspool)。

## 访问策略配置决策

`ALIYUN::DNS::AccessStrategy` 必填 `InstanceId`、`StrategyName`、`StrategyMode`、`DefaultAddrPoolType`、`DefaultMinAvailableAddrNum`、`DefaultAddrPool`。

- `StrategyMode` 取 `GEO`（基于地理位置）或 `LATENCY`（基于访问延时），且不允许更新；按调度目标选择。
- `DefaultAddrPool` 列表长度 1–100，列表项用 `Id` 引用地址池；`DefaultMinAvailableAddrNum` 范围为 1–400，最小场景也必须显式提供。
- 策略级负载均衡可选 `DefaultLbaStrategy`/`FailoverLbaStrategy`，取值同样为 `ALL_RR` 或 `RATIO`；选择 `RATIO` 时，在 `DefaultAddrPool[].LbaWeight` 或 `FailoverAddrPool[].LbaWeight` 提供池引用权重。
- 延迟优化可选 `DefaultLatencyOptimization`/`FailoverLatencyOptimization`（取 `OPEN`、`CLOSE`）；最大返回地址数可选 `DefaultMaxReturnAddrNum`/`FailoverMaxReturnAddrNum`（范围 1–8）。仅在业务需要这些调度能力时写入。
- 故障转移是可选能力：`FailoverAddrPool`、`FailoverAddrPoolType`、`FailoverMinAvailableAddrNum` 在 ROS 文档中均列为可选。启用故障切换时三者成套配置，类型与范围约束与默认池对应项一致；官方未给出显式条件必填规则，存疑时查询目标 schema。
- `Lines` 为字符串列表，具体线路代码取决于目标实例支持的线路范围；官方文档未列出完整枚举，不要臆造。`AccessMode` 的允许值同样未在官方文档中列出，需要使用时先查询目标 schema。
- `InstanceId`、`StrategyMode` 与 `DefaultAddrPoolType` 不允许原地更新；地址池引用列表项内字段也不允许原地更新。
- 输出属性是 `StrategyId`，不要按资源类型名写成 `AccessStrategyId`。

依据：[ALIYUN::DNS::AccessStrategy](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-accessstrategy)。

## 易错边界

- ROS 属性名、层级与枚举大小写以资源 schema 为准：不要把部分 GTM API 文档中的 `Address`、JSON 字符串或 `Ipv4` 写法直接用于 ROS；官方示例描述文字可能沿用 API 措辞，属性表与 `AllowedValues` 才是取值依据。
- 权重分层容易混淆：地址池内地址权重写在 `Addr[].LbaWeight`，策略引用地址池的权重写在 `DefaultAddrPool[].LbaWeight`/`FailoverAddrPool[].LbaWeight`。
- 健康检查、地址类型、实例 ID 与访问策略模式一旦创建后不易原地调整，应在初始设计时确认。
- 只补充必填、条件必填或业务明确要求的可选属性；健康检查、延迟优化、最大返回地址数等能力不主动补默认值。
