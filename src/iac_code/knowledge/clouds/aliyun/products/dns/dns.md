# 云解析 DNS（公网权威解析与全局流量管理）

云解析 DNS 把域名托管到阿里云权威 NS 后，用解析记录把主机记录映射到 IP、目标域名或文本等解析值；全局流量管理（GTM）在实例下用地址池、访问策略与健康检查做多地址调度和故障切换。产品面向公共云与 IDC 的全场景解析管理（[云解析 DNS 产品文档](https://help.aliyun.com/zh/dns/)）。本页只负责选型与导航，字段约束、依赖与局部写法见对应专题。模板能解析、能创建资源，都不等于解析已生效或云端健康。

## 先判断要改的是哪一层

- **给已托管域名添加或调整解析值**：用 `ALIYUN::DNS::DomainRecord`，域名由输入传入，不必重复创建托管域、注册域名或购买套餐；一条逻辑资源对应一条记录。见[维护公网权威解析记录](knowledge://clouds/aliyun/products/dns/dns-domain-records.md)。
- **把新域名接入托管、按分组归类**：用 `ALIYUN::DNS::Domain` 与 `ALIYUN::DNS::DomainGroup`。已在云解析托管的域名不要再声明；分组只归类，不新增域名、不加记录。见[域名接入托管与分组管理](knowledge://clouds/aliyun/products/dns/dns-domain-onboarding.md)。
- **需要付费版本能力（版本规格、DNS 防护、域名额度）**：用 `ALIYUN::DNS::Instance` 新购；仅添加解析记录不需要购买。见[选购付费解析实例](knowledge://clouds/aliyun/products/dns/dns-instance-edition.md)。
- **让已托管域名用上付费实例的版本能力或防护档位（可批量绑定）**：用 `ALIYUN::DNS::DomainAttachment`，`InstanceId` 指向已有或同栈新购的付费实例，`DomainNames`（1–100 个，Json 参数整体传入）给出要绑定的域名清单；只建立绑定关系，不购买实例、不新增托管、不加记录，两个属性均不允许原地更新。随购一次绑定可改用 `Instance` 的可选 `Domain`。路径取舍、实例代际与额度、可检查输出见[把域名绑定到付费解析实例](knowledge://clouds/aliyun/products/dns/dns-domain-attachment.md)。
- **按调用方给定的 IP 网段划分解析线路**：用 `ALIYUN::DNS::CustomLine`，仅在明确要求自定义线路时声明。见[自定义解析线路](knowledge://clouds/aliyun/products/dns/dns-custom-line.md)。
- **只读盘点账号下已有域名**：用数据源 `DATASOURCE::DNS::Domains`，不创建、不修改域名。见[查询账号已有域名](knowledge://clouds/aliyun/products/dns/dns-domains-datasource.md)。
- **多地址负载均衡与故障切换**：在**已有 GTM 实例**下组合 `ALIYUN::DNS::AddressPool`（一组同类型地址加负载均衡策略）与 `ALIYUN::DNS::AccessStrategy`（按访问来源选池、默认池不可用时切换）。见[GTM 地址池](knowledge://clouds/aliyun/products/dns/dns-address-pool.md)与[GTM 访问策略](knowledge://clouds/aliyun/products/dns/dns-access-strategy.md)。
- **为地址池单独声明健康检查监控**：用 `ALIYUN::DNS::MonitorConfig`，`AddrPoolId` 指向已有地址池，输出 `MonitorConfigId`。见[为地址池配置健康检查监控](knowledge://clouds/aliyun/products/dns/dns-monitor-config.md)。

## 会改变设计的关键约束

- **生效边界在模板之外**：域名所有权、注册商处的权威 NS 委派、同名记录冲突、套餐允许的 TTL 下限共同决定实际生效，模板本身无法完成或证明这些步骤。
- **不可更新字段意味着重建**：解析记录的 `DomainName`/`Type`/`Value`、地址池的 `InstanceId`/`Type`、访问策略的 `StrategyMode` 等不允许原地更新；调整前先确认 ROS 更新行为，再决定改模板还是新建对象。
- **GTM 相关资源都不创建实例**：地址池与访问策略靠 `InstanceId` 归属同一已有 GTM 实例，监控配置靠 `AddrPoolId` 归属已有地址池。需要新建 GTM 实例时先查 [ROS DNS 资源清单](https://help.aliyun.com/zh/ros/dns-resources)确认类型，不凭 API 名推断。
- **健康检查有两条路径**：同栈新建地址池、随池一次性定义检查行为时，用地址池内联健康检查属性（可选、均不允许更新）；地址池已存在或需要独立管理监控参数时，用 `ALIYUN::DNS::MonitorConfig`。两处同名属性的单位与取值范围不一致，取值不能互搬，对照与取舍见[为地址池配置健康检查监控](knowledge://clouds/aliyun/products/dns/dns-monitor-config.md)。
- **列表与映射用 Json 参数整体承接**：`CustomLine.IpSegment`、`MonitorConfig.IspCityNode`、`MonitorConfig.MonitorExtendInfo` 等 List/Map 属性，`Ref` 传入的是解析后的列表或映射，不是 JSON 字符串，且需满足各自的长度与范围约束。
- **存疑时按固定顺序查资料**：先在 [ROS DNS 资源清单](https://help.aliyun.com/zh/ros/dns-resources)确认资源类型，再到目标资源类型页或 GetResourceType 核对字段、嵌套结构、更新行为与输出属性，最后查产品文档确认业务前提与取值（如检测节点代码）。`AttributeInfo`、`MonitorExtendInfo`、访问策略 `Lines`、检测节点列表项等键名在部分文档中未展开；摘录只给出部分取值时仅作常见示例，不当作完整枚举。不凭 API/SDK 参数名推断 ROS 层级，输出属性名以资源定义为准，不按类型名臆造。
