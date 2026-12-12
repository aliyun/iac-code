# 阿里云云解析 DNS 产品指南

阿里云云解析 DNS 用于域名解析托管和公网权威解析：域名接入后，通过解析记录把主机记录映射到 IP、目标域名或文本等解析值；需要多地址调度、负载均衡和故障切换时，在全局流量管理（GTM）实例下组合地址池与访问策略。产品能力总览见[云解析 DNS 产品文档](https://help.aliyun.com/zh/dns/)。

本页是产品入口，聚焦资源选型、复用/创建判断和跨资源约束。字段级配置、排查和边界整理在同目录专题；账号库存、权限、部署结果与解析生效不在本页验证范围。

## 资源选型

- **已托管域名添加解析记录**：使用 `ALIYUN::DNS::DomainRecord`。前提是域名已经托管在当前账号；一条逻辑资源对应一条记录，不需要重复声明托管域或购买实例。配置判断见[域名接入与解析记录配置](knowledge://clouds/aliyun/products/dns/dns-domain-hosting-and-records.md)。
- **只读查询域名下存量解析记录**：使用 `DATASOURCE::DNS::DomainRecords`。以已托管域名为前提读取记录列表，输出 `DomainRecordIds` 或 `DomainRecords` 供核对与后续引用，不创建或修改记录；`DomainName` 必填，搜索条件分组与刷新策略见[解析记录列表查询](knowledge://clouds/aliyun/products/dns/dns-domain-records-query.md)。
- **新域名首次接入托管**：使用 `ALIYUN::DNS::Domain`。仅在域名尚未托管时创建；同栈添加记录时，记录的 `DomainName` 可引用该资源输出的 `DomainName`。详见[域名接入与解析记录配置](knowledge://clouds/aliyun/products/dns/dns-domain-hosting-and-records.md)。
- **新购付费解析实例**：使用 `ALIYUN::DNS::Instance`。当业务需要付费版本、DNS 防护、更多可绑定域名或公网缓存解析能力时采用；仅添加解析记录或查询存量域名不需要该资源。详见[付费解析实例选购](knowledge://clouds/aliyun/products/dns/dns-paid-instance-selection.md)。
- **缓存权威代理域名（回源已有权威 DNS）**：使用 `ALIYUN::DNS::CacheDomain`。企业已有自建或第三方权威 DNS、希望借助云上缓存解析对外服务而不用把记录迁入托管时采用，而不是普通托管加解析记录；前提是已有可关联的解析实例（`InstanceId` 必填，复用已有或同栈新购；新购实例按缓存公网区 `CachedPublicZone` 选型）。域名与源站 `Host`/`Port` 创建后不可原地更新，输出可引用 `DomainName`。详见[缓存域名接入与回源配置](knowledge://clouds/aliyun/products/dns/dns-cache-domain.md)。
- **只读查询存量域名**：使用 `DATASOURCE::DNS::Domains`。查询当前账号及调用凭证可见的已有托管域名，可按关键字、分组、资源组过滤；该数据源不创建、不修改域名，也不购买实例。详见[已有域名查询](knowledge://clouds/aliyun/products/dns/dns-domain-inventory-query.md)。
- **只读查询域名分组**：使用 `DATASOURCE::DNS::DomainGroups`。模板需要按分组过滤存量域名或核对分组清单，但调用方只掌握组名关键字、不掌握 `GroupId` 时，先用可选的 `KeyWord` 查询账号内已有域名分组，核对返回的 `GroupName` 与 `GroupId` 后，把目标 `GroupId` 衔接给 `DATASOURCE::DNS::Domains` 的分组过滤条件；该数据源只读，不创建、不修改分组。详见[域名分组查询](knowledge://clouds/aliyun/products/dns/dns-domain-groups-query.md)。
- **GTM 地址池**：使用 `ALIYUN::DNS::AddressPool`。前提是已有 GTM 实例并填写其 `InstanceId`；本资源组织一组同类型 IPv4、IPv6 或域名地址并配置负载均衡，不创建 GTM 实例。详见[全局流量管理地址池与访问策略](knowledge://clouds/aliyun/products/dns/dns-gtm-traffic-management.md)。
- **GTM 访问策略**：使用 `ALIYUN::DNS::AccessStrategy`。前提是已有 GTM 实例和地址池；策略按地理位置或访问延时选择默认地址池，并可在默认池不可用时切换到故障转移池。详见[全局流量管理地址池与访问策略](knowledge://clouds/aliyun/products/dns/dns-gtm-traffic-management.md)。
- **预先登记容灾预案**：使用 `ALIYUN::DNS::RecoveryPlan`。故障地址池已存在并经业务确认、需要在模板中预先新增容灾预案而非事后手工登记时采用；`FaultAddrPool` 与 `Name` 必填且允许更新，输出可引用 `RecoveryPlanId`。它是预案登记，与访问策略内的故障转移池用途不同，官方未描述执行或切流语义。详见[容灾预案预先登记](knowledge://clouds/aliyun/products/dns/dns-recovery-plan.md)。

## 复用已有资源与同栈创建

- **域名已托管**：把域名作为输入传给 `ALIYUN::DNS::DomainRecord`。不要为了添加记录重复声明 `ALIYUN::DNS::Domain`，也不要用 `DATASOURCE::DNS::Domains` 代替托管资源。
- **域名同栈新接入**：先声明 `ALIYUN::DNS::Domain`，记录资源的 `DomainName` 用 `Fn::GetAtt` 引用其 `DomainName` 输出，使依赖关系留在模板内。
- **付费实例**：既有实例或套餐满足要求时复用既有信息；确需新购或调整套餐能力时才声明 `ALIYUN::DNS::Instance`。
- **GTM 资源**：地址池与访问策略的 `InstanceId` 指向同一个已有 GTM 实例。不要凭字段同名把 `ALIYUN::DNS::Instance` 的 `InstanceId` 当作 GTM 实例 ID；是否可引用应以对应资源 schema 或明确的实例输入为依据。
- **地址池引用**：同栈创建地址池时，策略用 `Fn::GetAtt` 取 `AddrPoolId`；复用已有地址池时传入确认过的地址池 ID，不用名称代替 ID。

## 入口级关键约束

- `ALIYUN::DNS::DomainRecord` 的根域主机记录写 `RR: @`，不要留空；MX 记录需要 `Priority`；CNAME 的值是目标域名而非 URL；TTL 实际下限受套餐影响。
- `ALIYUN::DNS::Domain` 的 `DomainName` 不允许原地更新；变更域名应重新评估托管关系，不能靠修改该属性迁移。
- `ALIYUN::DNS::Instance` 需要同时确定 `Version`、`InstanceType`、`DomainNumbers`、`DNSSecurity` 与 `Period`/`PeriodUnit`；版本与实例类型的配套条件以官方资源 schema 为准。
- `DATASOURCE::DNS::Domains` 输出 `DomainIds` 与 `Domains`；空集合应先核对账号存量与过滤范围，不应视为语法错误或改写引用。
- GTM 策略侧 `DefaultAddrPoolType`/`FailoverAddrPoolType` 必须与被引用地址池的 `Type` 一致；输出属性名是 `AddrPoolId` 与 `StrategyId`，不能按资源类型名臆造。

## 官方资料入口

- [云解析 DNS 产品文档](https://help.aliyun.com/zh/dns/)
- [ALIYUN::DNS::Domain](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-domain)
- [ALIYUN::DNS::DomainRecord](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-domainrecord)
- [ALIYUN::DNS::Instance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-instance)
- [ALIYUN::DNS::CacheDomain](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-cachedomain)
- [DATASOURCE::DNS::DomainGroups](https://help.aliyun.com/zh/ros/developer-reference/datasource-dns-domaingroups)
- [DATASOURCE::DNS::DomainRecords](https://help.aliyun.com/zh/ros/developer-reference/datasource-dns-domainrecords)
- [DATASOURCE::DNS::Domains](https://help.aliyun.com/zh/ros/developer-reference/datasource-dns-domains)
- [ALIYUN::DNS::AddressPool](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-addresspool)
- [ALIYUN::DNS::AccessStrategy](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-accessstrategy)
- [ALIYUN::DNS::RecoveryPlan](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-recoveryplan)
