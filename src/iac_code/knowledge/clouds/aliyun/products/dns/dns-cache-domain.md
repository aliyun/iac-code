# 缓存域名接入与回源配置

返回主入口：[阿里云云解析 DNS 产品指南](knowledge://clouds/aliyun/products/dns/dns.md)。

本专题覆盖 `ALIYUN::DNS::CacheDomain`，用于在已有解析实例下添加 DNS 权威代理域名（缓存域名）：由云上缓存解析对外服务，解析结果按配置回源到企业自建或第三方权威 DNS 服务器。解析数据仍由源权威 DNS 维护，本资源不创建解析实例，也不把解析记录迁入云上托管。完整属性表与实时允许值见[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-cachedomain)。

## 何时采用

- 企业源站已有自建或第三方权威 DNS，希望借助云上缓存解析对外服务、又不把记录迁到云端逐条维护时，添加缓存域名并配置回源；云上按缓存 TTL 上下限提供结果。
- 解析数据计划托管到阿里云、逐条维护记录时，仍走普通托管路径：`ALIYUN::DNS::Domain` 接入托管、`ALIYUN::DNS::DomainRecord` 添加记录，见[域名接入与解析记录配置](knowledge://clouds/aliyun/products/dns/dns-domain-hosting-and-records.md)。缓存域名不是普通托管加记录的替代写法，也不要在缓存场景逐条搬运源站记录。
- 只做多地址调度、负载均衡或故障切换时改用 GTM 地址池与访问策略，见[全局流量管理地址池与访问策略](knowledge://clouds/aliyun/products/dns/dns-gtm-traffic-management.md)，与本资源场景不同。

## 实例前提与引用

- `InstanceId` 必填，指向可关联的云解析付费解析实例；本资源不购买实例。声明前先确定实例来源：
  - **复用已有实例**：传入确认过的实例 ID，并确认其类型与版本支持缓存场景。
  - **同栈新购实例**：先声明 `ALIYUN::DNS::Instance`，本资源 `InstanceId` 用 `Fn::GetAtt` 取其 `InstanceId` 输出，把依赖留在模板内。
- 缓存场景选购实例时，`InstanceType` 对应 `CachedPublicZone`（缓存公网区），`Version` 允许值中包含 `version_cached_basic`；`Version` 与 `InstanceType` 的配套条件官方摘录不完整，以官方资源 schema 为准，选购判断见[付费解析实例选购](knowledge://clouds/aliyun/products/dns/dns-paid-instance-selection.md)。
- 关联的是云解析付费解析实例，不要凭字段同名把 GTM 实例 ID 填入本资源。
- 源 DNS 服务器须在部署前已存在并由业务确认；本资源不创建源站，也不验证源站可达性。

依据：[ALIYUN::DNS::CacheDomain](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-cachedomain)、[ALIYUN::DNS::Instance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-instance)。

## 回源与缓存决策

- `DomainName` 必填，是 DNS 缓存域的域名，不允许原地更新；接入哪个域名应在创建前一次定型。
- `SourceDnsServer` 必填，为源 DNS 服务器列表，最多 100 项；每项必填 `Host`（主机）与 `Port`（端口），两者均为字符串类型，`Port` 不要写成数字。常见示例（局部片段）：`[{"Host": "ns1.example.com", "Port": "53"}]`，实际主机与端口按源站信息填写。
- `SourceProtocol` 必填，回源协议取 `TCP` 或 `UDP`，默认 `UDP`；按源站支持的协议选择，需要 TCP 回源时显式写入 `TCP`。
- `SourceEdns` 必填，按源 DNS 服务器是否支持 EDNS 选择：支持取 `SUPPORT`，不支持取 `NOT_SUPPORT`，不要默认源站支持或凭默认猜测。
- `CacheTtlMin` 与 `CacheTtlMax` 必填（Integer），分别是缓存记录 TTL 的下限与上限，取值范围均为 30–86400；按业务对记录新鲜度与回源压力的权衡成对设定。两属性允许更新，调整缓存时效可原地更新。
- `Remark` 可选，为 DNS 缓存域的备注，允许更新；无备注需求时不写。

依据：[ALIYUN::DNS::CacheDomain](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-cachedomain)。

## 更新边界与输出引用

- 不允许原地更新的是 `DomainName` 与 `SourceDnsServer` 列表项内的 `Host`、`Port`；更换域名或源站主机、端口不能靠修改这些属性完成，应在创建前一次定型，后续变更需评估重建或变更流程。
- `InstanceId`、`SourceDnsServer` 列表本身、`CacheTtlMin`、`CacheTtlMax`、`SourceProtocol`、`SourceEdns`、`Remark` 按官方文档允许更新；变更前仍按目标 ROS 版本的实时 schema 确认，更换关联实例前先确认目标实例可承接该缓存域名。
- 可引用输出仅 `DomainName`（DNS 缓存的域名），用 `Fn::GetAtt` 获取，局部片段如 `{"Fn::GetAtt": ["<CacheDomain 资源逻辑 ID>", "DomainName"]}`，逻辑 ID 以实际模板为准；官方返回值仅列出该属性，不要按资源类型名臆造 `CacheDomainId` 等其他输出。

## 易错边界

- 缺少可关联实例就声明本资源：`InstanceId` 必填，先复用已有实例或按付费实例专题同栈新购，再添加缓存域名。
- 把缓存域名当普通托管使用：声明本资源不会创建解析记录，也不迁移源站记录；需要云上直接维护记录时仍用 `ALIYUN::DNS::Domain` 与 `ALIYUN::DNS::DomainRecord`。
- `Port` 写成数字、源站列表超过 100 项、TTL 超出 30–86400、EDNS 或协议取值不符允许值，都是 schema 层面的配置错误；取值与约束以官方资源 schema 为准。
- 创建或模板校验成功不代表源 DNS 服务器可达、EDNS 能力匹配、回源正常或公网解析已生效；这些属于部署后核对。
