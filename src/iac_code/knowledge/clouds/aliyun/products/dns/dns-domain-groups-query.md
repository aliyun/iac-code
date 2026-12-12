# 域名分组查询

返回主入口：[阿里云云解析 DNS 产品指南](knowledge://clouds/aliyun/products/dns/dns.md)。

本专题覆盖 `DATASOURCE::DNS::DomainGroups`。它是只读数据源，用于获取当前账号云解析 DNS 的域名分组列表，可核对分组清单或为域名查询取得分组 ID；不创建、不修改、不删除分组，也不返回域名明细。完整属性表、语言取值与官方示例见[DATASOURCE::DNS::DomainGroups](https://help.aliyun.com/zh/ros/developer-reference/datasource-dns-domaingroups)。

## 何时采用

- 模板需要按域名分组过滤存量域名，但调用方只掌握组名关键字、不掌握分组 `GroupId`：先用本数据源查询账号内已有分组，核对 `GroupName` 后把对应 `GroupId` 提供给 `DATASOURCE::DNS::Domains` 的 `GroupId` 条件；域名明细查询见[已有域名查询](knowledge://clouds/aliyun/products/dns/dns-domain-inventory-query.md)。
- 需要核对账号内分组清单、分组 ID 或分组名称，供输出、审计或后续引用时采用。
- 已确认目标 `GroupId`，或目标本身是查找具体域名而非选择分组时，不需要先查分组列表，应直接按已知条件查询域名。
- 需要创建、改名、调整域名归属或删除分组时，本数据源不适用；先查询[云解析 DNS 产品文档](https://help.aliyun.com/zh/dns/)确认可用方式，不要把只读查询当变更资源。

## 查询条件与刷新决策

- `KeyWord` 为可选字符串，表示组名关键字，官方说明支持按 `%KeyWord%` 模式模糊搜索且不区分大小写。它用于缩小分组范围，不是组名精确匹配，也不是域名关键字；模糊匹配可能返回多个分组，下游引用前应核对 `GroupName`。
- 未写入 `KeyWord` 时，模板未提供组名关键字筛选；返回仍受账号与调用凭证可见范围影响。官方摘录未给出其他缺省过滤语义，需要完整行为时查官方资源 schema。
- `RefreshOptions` 控制资源栈更新时是否刷新数据源，官方默认值为 `Never`，可选 `Always`。默认行为下更新栈不重新查询分组；分组可能在栈外被新增或调整、且本次更新必须反映最新分组清单时，显式写入 `Always`。已确认沿用查询结果即可时保留默认。
- `Never` 只表示更新栈时不重新查询，不表示数据源不存在或不生效。
- `Lang` 为可选字符串，表示语言。官方摘录未列出允许值，设置前先查询目标官方 schema，不要按其他 DNS 资源的取值推断。
- 刷新策略只影响栈更新时的重新查询，不弥补账号无分组、权限不足或关键字无命中；查询结果仍反映当前账号与调用凭证权限下的实际状态。

## 输出引用与空结果语义

- 可用 `Fn::GetAtt` 输出为 `DomainGroupIds` 与 `DomainGroups`：前者是域名分组 ID 列表，后者是同一次查询返回的域名分组结构列表。两者来自同一组查询条件，不要假设范围不同。
- `DomainGroups` 中官方列出的结构字段包括 `GroupId`、`GroupName`、`DomainCount`。需要整组命中 ID 集合时引用 `DomainGroupIds`；需要按名称核对目标分组并读取其 ID 时引用 `DomainGroups`，不要用 `GroupName` 代替 `GroupId`。完整字段与 `DomainCount` 统计口径以官方 schema 为准。
- `DomainGroupIds` 是分组 ID 列表，不是域名 ID 列表；把它传给期望域名 ID 的字段会造成引用目标错误。
- 引用 ID 列表的最短局部片段：`{"Fn::GetAtt": ["<DomainGroups 资源逻辑 ID>", "DomainGroupIds"]}`；资源逻辑 ID 以实际模板为准。输出属性名按官方拼写，不要臆造 `DomainGroupId`、`GroupIds` 或 `GroupList`。
- 返回空列表表示当前账号与当前查询条件下没有匹配分组，不是模板语法错误。排查顺序：先核对账号与调用凭证是否有分组可见；再核对 `KeyWord` 的模糊关键字、拼写与大小写假设；最后核对输出属性拼写和下游引用。
- 离线模板校验不能证明账号中存在匹配分组，也不能证明运行时具备域名分组查询权限；这两项属于部署后核对。

## 与域名查询的衔接

- `DATASOURCE::DNS::Domains` 的 `GroupId` 条件使用分组 ID，不用分组名称代替。分组 ID 未知时，先由本数据源返回的 `GroupId` 提供取值，再进入域名查询；分组与域名是两次只读查询，不要把两个数据源的输出属性混用。
- 本数据源解决“分组 ID 或分组清单从何而来”；`DATASOURCE::DNS::Domains` 解决“该分组下有哪些域名”。需要域名明细、域名 ID 或 DNS 服务器信息时，转到[已有域名查询](knowledge://clouds/aliyun/products/dns/dns-domain-inventory-query.md)。
- 两个数据源都不产生业务资源。分组查询为空与域名查询为空时，应分别核对分组条件和域名过滤条件，而不是改写资源类型或输出引用。

依据：[DATASOURCE::DNS::DomainGroups](https://help.aliyun.com/zh/ros/developer-reference/datasource-dns-domaingroups)、[DATASOURCE::DNS::Domains](https://help.aliyun.com/zh/ros/developer-reference/datasource-dns-domains)。
