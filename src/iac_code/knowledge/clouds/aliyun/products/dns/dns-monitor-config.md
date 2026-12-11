# 为地址池配置健康检查监控（ALIYUN::DNS::MonitorConfig）

相关专题：[GTM 地址池](knowledge://clouds/aliyun/products/dns/dns-address-pool.md)、[GTM 访问策略](knowledge://clouds/aliyun/products/dns/dns-access-strategy.md)。

## 何时采用

`ALIYUN::DNS::MonitorConfig` 为**已有地址池**声明一份健康检查监控配置：指定检查协议、检查间隔、超时、判定次数与检测节点，用于判断地址池中地址的健康状态。适合地址池已经存在（由别的模板或控制台创建）、需要单独用 ROS 管理其监控配置的场景。

如果地址池本身也在同一模板中新建，且希望随池一次性定义检查行为，可以直接使用 `ALIYUN::DNS::AddressPool` 的内联健康检查属性（`MonitorStatus`、`ProtocolType`、`Interval`、`Timeout`、`EvaluationCount`、`IspCityNode`、`MonitorExtendInfo`），这些属性可选且均不允许更新。两条路径如何互相影响（同一地址池上是否可并存、是否覆盖）在离线资料中没有说明，需要按 GTM 产品文档与目标资源定义核对，不要假设其中一条会自动接管另一条。

本资源不创建地址池、不创建 GTM 实例，也不生成解析记录或访问策略。

## 依赖与前提

- **必须先有地址池**：`AddrPoolId`（String）必填，填已有地址池的 ID；同栈新建地址池时用 `Fn::GetAtt` 取 `ALIYUN::DNS::AddressPool` 的 `AddrPoolId`，不要填地址池名称。
- **地址池归属已有 GTM 实例**：地址池的 `InstanceId` 必填且不允许更新，因此监控配置的环境前提是账号下已有 GTM 实例与目标地址池；监控配置本身没有实例属性。
- **与访问策略的衔接**：访问策略通过 `DefaultAddrPool[].Id` / `FailoverAddrPool[].Id` 引用同一地址池，并按最小可用地址数（`DefaultMinAvailableAddrNum`、`FailoverMinAvailableAddrNum`）与故障转移池工作。监控配置提供的是地址健康判定输入，具体判定与切换行为以 GTM 产品文档为准；三者应指向同一个地址池 ID，避免策略引用的池与被监控的池不一致。
- 模板校验通过只说明结构与引用正确，不代表账号中存在该地址池、凭证有权限，或健康检查已在云端运行。

## 会改变配置的约束

以下取值来自官方资源定义（[ALIYUN::DNS::MonitorConfig](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-monitorconfig)），七个属性在该定义中均为必填：

- **协议决定扩展信息**：`ProtocolType`（String）官方列出 `HTTP`、`HTTPS`、`PING`、`TCP`。`MonitorExtendInfo`（Map）的键随协议变化，HTTP/HTTPS 的说明中出现 `port`（健康检查端口）、`host` 等键，但摘录不完整；其他协议的键名未给出。先定协议，再按目标官方 schema 补齐该协议所需键，不要凭 API 参数或另一种协议的键名推断。
- **时间单位与范围不同于地址池内联属性**：`Interval` 单位为秒，范围 1–60；`Timeout` 单位为**毫秒**，范围 1–10000；`EvaluationCount`（判定次数）范围 1–3。地址池内联的同名属性文档标注范围为 1–9999999 且 `Timeout` 单位为秒，两处不可互相套用；把地址池里的秒值直接填进本资源的 `Timeout` 会得到完全不同的超时语义。
- **检测节点数量上限**：`IspCityNode`（List）最多 50 项；最小项数在摘要中未给出。地址池同名属性为 1–20 项的列表，项内 `CityCode`、`IspCode` 均可选。本资源的列表项字段未在摘要中展开；需要在模板内逐项构造时先查本资源的官方 schema，节点代码取值查 GTM 官方文档，不要臆造枚举。
- **更新行为未标注**：摘要未给出各属性的允许更新标记。需要原地调整检查协议或时间参数时，先查目标资源定义确认是更新还是重建；作为对照，地址池内联健康检查属性明确不允许更新。
- 其他部署模式的条件必选项以对应资源定义为准；只补齐必填与用户明确要求的属性，不主动补默认值。

## 可引用输出与局部写法

可引用输出属性为 `MonitorConfigId`（`Fn::GetAtt` 的第二元素），不要写成 `MonitorId`、`ConfigId` 等臆造名称，也不要把地址池 ID 当作监控配置 ID 输出。

最短局部片段（占位符需替换，非完整模板；前提是同栈已声明地址池资源，七个必填属性齐全）：

```yaml
Resources:
  <监控配置逻辑ID>:
    Type: ALIYUN::DNS::MonitorConfig
    Properties:
      AddrPoolId: {Fn::GetAtt: [<地址池逻辑ID>, AddrPoolId]}
      ProtocolType: {Ref: <协议参数名>}
      Interval: {Ref: <间隔参数名>}          # 秒，1–60
      Timeout: {Ref: <超时参数名>}           # 毫秒，1–10000
      EvaluationCount: {Ref: <判定次数参数名>}  # 1–3
      IspCityNode: {Ref: <检测节点参数名>}     # Json 参数承接列表，最多 50 项
      MonitorExtendInfo: {Ref: <扩展信息参数名>}  # Json 参数承接映射，键随协议而定
Outputs:
  <输出名>:
    Value:
      Fn::GetAtt: [<监控配置逻辑ID>, MonitorConfigId]
```

若地址池已存在于模板之外，把 `AddrPoolId` 改为 `Ref` 一个传入地址池 ID 的 String 参数即可，其余属性不变。数值属性用数字或 Number 参数传入，检测节点与扩展信息用 Json 参数整体承接（`Ref` 得到解析后的列表/映射，不是 JSON 字符串）；需要遮蔽回显时在该参数定义内写 `NoEcho: true`。

## 容易踩的坑

- 把 `Timeout` 当秒填写，或把 `EvaluationCount` 填成大于 3 的值：本资源的范围比地址池内联属性紧得多。
- 用地址池名称、GTM 实例 ID 或策略 ID 充当 `AddrPoolId`。
- 只写协议不写 `MonitorExtendInfo`，或给 PING/TCP 套用 HTTP 的键名：扩展信息是必填项，键集合按协议核对。
- 认为声明了监控配置就等于故障切换已生效：切换还取决于访问策略的池引用、最小可用地址数与故障转移池配置，见[GTM 访问策略](knowledge://clouds/aliyun/products/dns/dns-access-strategy.md)。

## 来源

- https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-monitorconfig
- 地址池内联健康检查属性：https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-addresspool
- 产品文档：https://help.aliyun.com/zh/dns/
