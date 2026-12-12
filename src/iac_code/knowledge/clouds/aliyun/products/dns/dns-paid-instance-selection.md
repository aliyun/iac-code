# 付费解析实例选购

返回主入口：[阿里云云解析 DNS 产品指南](knowledge://clouds/aliyun/products/dns/dns.md)。

本专题覆盖 `ALIYUN::DNS::Instance`，用于在需要付费能力时新购云解析 DNS 实例。它不是解析记录、托管域或存量查询的前置资源；已托管域名添加记录或用 `DATASOURCE::DNS::Domains` 查询域名都不需要声明它。

## 何时采用

- 需要指定付费版本、可托管域名数量、DNS 攻击防护等级、续费方式或实例绑定的域名时，新购实例并声明 `ALIYUN::DNS::Instance`。
- 既有实例或套餐满足业务要求时，复用既有实例信息，不要重复购买。
- `ALIYUN::DNS::Instance` 输出 `InstanceId`。该输出是否可被其他 DNS/GTM 资源引用，必须以对应资源 schema 或明确的实例输入为依据，不凭字段同名推断。

## 关键选择

- `InstanceType` 取 `HostedPublicZone` 或 `CachedPublicZone`，分别对应托管公网区与缓存公网区；按权威托管还是缓存场景选择，与 `Version` 的配套条件以官方资源 schema 为准。缓存公网区实例下添加缓存域名（权威代理）并回源自建/第三方权威 DNS 的判断见[缓存域名接入与回源配置](knowledge://clouds/aliyun/products/dns/dns-cache-domain.md)。
- `Version` 必填，允许值为 `version_personal`、`version_enterprise_basic`、`version_enterprise_advanced`、`version_cached_basic`。官方说明创建后仅支持升级，初始版本应按当前业务能力选择。
- `DNSSecurity` 必填，取值 `no`、`basic`、`advanced`，按是否需要 DNS 攻击防护以及防护等级选择。
- `DomainNumbers` 必填，范围为 1–100，表示可绑定域名数量；应覆盖当前及计划接入的域名数。它是域名数量约束，不是解析记录数量。
- `Period` 与 `PeriodUnit` 必填且成套判断：`PeriodUnit` 取 `Year` 或 `Month`；当前 ROS schema 摘录中，`Year` 为 1、2，`Month` 为 1、2、3、6。不同文档版本如有差异，以实时 schema 为准。
- `RenewalStatus` 可选，取 `AutoRenewal` 或 `ManualRenewal`，按续费责任选择。
- `Domain` 可选，用于绑定域名，多个域名按官方说明使用英文逗号分隔。绑定域名不等于创建解析记录，记录仍需 `ALIYUN::DNS::DomainRecord`。

依据：[ALIYUN::DNS::Instance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-instance)。

## 易错边界

- 只是给已托管域名添加普通解析记录或只读查询域名时声明本资源，会造成不必要的购买。
- `DomainNumbers` 与解析记录规模无关；记录数量不受该属性约束。
- `InstanceId` 是本资源的输出属性名；引用时不要写成 `Id`，也不要按资源类型名臆造其他输出。
- 实例购买字段应在创建前一次定型：`Version` 仅支持升级，其余购买字段的更新行为先按实时 ROS schema 确认。本资源不验证域名所有权、不改变注册商 NS 委派，也不代表解析记录已生效。
