# 解析记录列表查询

返回主入口：[阿里云云解析 DNS 产品指南](knowledge://clouds/aliyun/products/dns/dns.md)。

本专题覆盖 `DATASOURCE::DNS::DomainRecords`。它用于查询一个已托管域名下的存量解析记录，返回记录 ID 列表与记录明细，供模板输出、核对记录状态或供后续逻辑引用；数据源只读，不创建、不修改、不删除解析记录，也不托管域名或购买实例。完整属性、取值枚举与可运行示例见[DATASOURCE::DNS::DomainRecords 官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-dns-domainrecords)。

## 何时采用与资源边界

- 模板已经知道目标域名，需要读取该域名下已有解析记录、输出记录 ID 清单、核对记录状态或供后续引用时采用。
- 需要创建或修改单条解析记录时，改用 `ALIYUN::DNS::DomainRecord`，配置决策见[域名接入与解析记录配置](knowledge://clouds/aliyun/products/dns/dns-domain-hosting-and-records.md)；域名尚未托管时先用 `ALIYUN::DNS::Domain` 接入，查询记录不能代替托管。
- 只需要确认账号内有哪些托管域名、域名 ID 或 DNS 服务器时，改用 `DATASOURCE::DNS::Domains` 做域名列表查询，见[已有域名查询](knowledge://clouds/aliyun/products/dns/dns-domain-inventory-query.md)；本数据源以确定的 `DomainName` 为前提，查询对象是该域名下的记录。
- 只掌握域名分组、不掌握目标分组 ID 时，先通过 `DATASOURCE::DNS::DomainGroups` 取得并核对 `GroupId`，见[域名分组查询](knowledge://clouds/aliyun/products/dns/dns-domain-groups-query.md)。
- 只做解析记录查询本身不需要为此声明 `ALIYUN::DNS::Instance`；付费实例按能力需求选择，见[付费解析实例选购](knowledge://clouds/aliyun/products/dns/dns-paid-instance-selection.md)。

## 查询条件与刷新决策

- `DomainName` 必填，应是当前账号与调用凭证可见的已托管域名。它是域名本身，不含 `RR` 主机记录，也不是把主机记录拼接进域名后的完整解析值。
- `GroupId` 可选，用于把查询限定到域名分组；应传入已确认的分组 ID，不能替代必填的 `DomainName`，也不能凭分组名称推断目标域名。
- 搜索条件按 `SearchMode` 分组，不要同时声明两套条件并期待它们叠加：
  - 取 `LIKE` 或 `EXACT` 时只使用 `KeyWord`；传入 `RRKeyWord`、`TypeKeyWord`、`ValueKeyWord`、`Type`、`Line`、`Status` 不会参与该次搜索。
  - 取 `ADVANCED` 时使用 `RRKeyWord`、`TypeKeyWord`、`ValueKeyWord`、`Type`、`Line`、`Status` 组合筛选；需要同时按主机记录、记录值、类型、线路或状态缩小范围时显式选择该模式。
  - 未设置 `SearchMode` 时，按是否传入 `KeyWord` 区分：传入 `KeyWord` 时按 `LIKE` 处理；未传入 `KeyWord` 时，`RRKeyWord` 与 `ValueKeyWord` 支持模糊查询，`TypeKeyWord`、`Type`、`Line`、`Status` 支持精确查询。
- 官方说明的匹配口径：`RRKeyWord`、`ValueKeyWord` 前后模糊匹配；`KeyWord`、`TypeKeyWord` 全匹配；这些关键字均不区分大小写。`Type`、`Line` 的完整取值以官方资源 schema 与产品定义为准，不要把常见示例当作完整枚举或校验白名单；`Status` 官方列出的常见取值为 `Enable`、`Disable`，完整定义仍以官方资源 schema 为准。`Line` 的官方默认值为 `default`，在参与筛选而未显式写入时查询按默认线路过滤；核对其他线路上的解析记录应显式写入目标线路。
- `Direction`、`OrderBy`、`Lang` 只影响排序或返回语言，不改变查询对象；需要使用时查官方资源 schema。
- `RefreshOptions` 控制资源栈更新时是否重新查询，默认 `Never`，可选 `Always`。栈外记录可能被新增、修改或删除、且本次更新必须反映最新记录清单时，才显式写入 `Always`；已确认沿用既有查询结果即可时保留默认。`Never` 只表示更新栈时不重新查询，不表示数据源不存在或输出无效。

## 输出引用与空结果排查

- 可用 `Fn::GetAtt` 输出为 `DomainRecordIds` 与 `DomainRecords`：前者是解析记录 ID 列表，后者是同一次查询返回的解析记录列表。两者来自同一组查询条件，不要假设范围不同。
- 需要记录 ID 清单或后续引用时使用 `DomainRecordIds`；需要核对状态、类型、值等明细时使用 `DomainRecords`，返回字段以官方 schema 为准。最短局部引用片段：`{"Fn::GetAtt": ["<DomainRecords 资源逻辑 ID>", "DomainRecordIds"]}`；资源逻辑 ID 以实际模板为准。
- `DomainRecordIds` 是解析记录 ID，不是域名 ID、记录值或主机记录；输出属性名按官方拼写，不要臆造 `RecordIds`、`DomainRecordList` 或 `RecordList`。
- 返回空列表表示当前账号、目标域名与查询条件下没有匹配解析记录，不是模板语法错误，也不应通过改写资源类型或输出属性来“消除”空结果。
- 排查顺序：先核对域名是否已托管在当前账号、调用凭证是否可查询、`DomainName` 是否为托管域名本身；再核对筛选条件与 `SearchMode`，特别是 `LIKE`/`EXACT` 下细粒度条件无效，以及 `Line` 参与筛选而未显式写入时按默认线路 `default` 过滤；最后核对输出属性拼写与下游引用。离线模板校验不能证明账号中存在匹配记录，也不能证明运行时具备查询权限。

依据：[DATASOURCE::DNS::DomainRecords](https://help.aliyun.com/zh/ros/developer-reference/datasource-dns-domainrecords)。
