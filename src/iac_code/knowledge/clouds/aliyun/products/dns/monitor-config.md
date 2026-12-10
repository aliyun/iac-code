# 地址池健康检查（ALIYUN::DNS::MonitorConfig）

返回产品入口：[云解析 DNS](knowledge://clouds/aliyun/products/dns/dns.md)。

`ALIYUN::DNS::MonitorConfig` 为地址池创建独立的健康检查配置（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-monitorconfig)）。

## 何时采用

- GTM 容灾切换、就近接入等场景需要探测地址池可用性并据此决定流量走向时，用本资源定义探测协议、检查频率、超时与判定条件。
- 只做静态解析、不需要按健康状态切换时用 `ALIYUN::DNS::DomainRecord`（见[添加与修改解析记录](knowledge://clouds/aliyun/products/dns/domain-records.md)），不需要本资源。
- 本资源只创建健康检查；故障切换如何引用该检查由地址池与 GTM 侧配置决定，不在本资源属性内。

## 地址池来源与依赖

- `AddrPoolId` 必填，指向被监控的地址池。地址池已由其他流程或 GTM 侧管理时，把地址池 ID 作为参数传入并以 `Ref` 引用。
- 同栈创建地址池用 `ALIYUN::DNS::AddressPool`，它依附 GTM 实例（`InstanceId` 必填），其余必填字段与枚举见[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-addresspool)。绑定前先核对该资源的输出是否提供可用于 `AddrPoolId` 的地址池 ID：确认后再用 `Fn::GetAtt` 绑定，否则仍按外部输入处理。两套资源的字段与 ID 不要互相套用。

## 内联监控还是独立检查

- `ALIYUN::DNS::AddressPool` 自带可选的内联监控字段，随地址池一起声明；`MonitorConfig` 是独立资源，有自己的生命周期与 `MonitorConfigId` 输出，需要把健康检查作为独立资源管理时选它。
- 两侧取值范围与单位并不相同（例如 `Timeout`：本资源为毫秒，地址池内联监控为秒），不要在两处之间照搬取值；内联字段与本资源各属性是否允许更新，分别查各自官方定义的「允许更新」列。

## 必填属性与取值范围

官方资源定义中以下七个属性均为必填；其他条件必选项按对应资源定义核对。

- 频率与判定：`Interval` 检查间隔，整数，单位秒，1~60；`Timeout` 超时时间，整数，单位毫秒，1~10000；`EvaluationCount` 判定次数，整数，1~3。`Interval` 与 `Timeout` 量纲不同，不要混用同一单位。
- 探测节点：`IspCityNode` 列表，最多 50 项；列表项按官方定义提供城市与运营商编码（`CityCode`、`IspCode`）。完整编码表本页未收录，使用前核对官方探测节点定义，不要自造编码。
- 协议：`ProtocolType` 官方取值为 `HTTP`、`HTTPS`、`PING`、`TCP`。
- 扩展信息：`MonitorExtendInfo` 是 map（JSON 对象），字段随协议变化；HTTP/HTTPS 场景常见包含 `port`（健康检查端口）、`host` 等字段。完整字段清单本页未收录，必须按所选协议查官方资源定义与云解析健康检查 API 说明后再填写；切换 `ProtocolType` 时同步重写该 map，使扩展字段与新协议匹配。

## 输出与易错边界

- 用 `Fn::GetAtt` 取 `MonitorConfigId`（健康检查配置 ID）核对所创建的配置；它只标识创建出的配置，不代表探测已运行或切换已生效，运行状态在 GTM 侧核对。
- 常见错误：把 `Timeout` 按秒填写、`EvaluationCount` 超过 3、`Interval` 超过 60、节点超过 50 项、扩展字段与所选协议不匹配。
- 模板校验或部署成功不代表权限、库存或运行时健康已验证。

最短局部片段（占位符与常见示例值，非完整模板；`MonitorExtendInfo` 需按所选协议核对完整字段）：

```json
{
  "<逻辑ID>": {
    "Type": "ALIYUN::DNS::MonitorConfig",
    "Properties": {
      "AddrPoolId": { "Ref": "<地址池ID参数>" },
      "ProtocolType": "HTTP",
      "Interval": 60,
      "Timeout": 3000,
      "EvaluationCount": 1,
      "IspCityNode": [ { "CityCode": "<城市编码>", "IspCode": "<运营商编码>" } ],
      "MonitorExtendInfo": { "port": 80 }
    }
  }
}
```
