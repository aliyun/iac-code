# 已有域名查询

返回主入口：[阿里云云解析 DNS 产品指南](knowledge://clouds/aliyun/products/dns/dns.md)。

本专题覆盖 `DATASOURCE::DNS::Domains`。它是只读数据源，用于查询当前账号云解析 DNS 中已存在的托管域名，可按关键字、域名分组、资源组等条件过滤；不注册、不托管、不修改域名，也不购买实例。查询结果反映查询时账号与调用凭证权限下的实际状态。

## 何时采用

- 需要在模板中读取账号下已有域名列表、域名 ID 集合或域名详情，供输出、核对或后续引用时采用。
- 需要按域名关键字、域名分组或资源组缩小查询范围时采用。
- 目标是查询某个已确定域名下的解析记录时，改用 `DATASOURCE::DNS::DomainRecords`；域名列表查询回答“账号内有哪些域名”，记录列表查询以必填 `DomainName` 为前提，见[解析记录列表查询](knowledge://clouds/aliyun/products/dns/dns-domain-records-query.md)。
- 不适用于“让域名出现”：账号下尚无托管域名时，先用 `ALIYUN::DNS::Domain` 新增托管；需要添加解析记录时用 `ALIYUN::DNS::DomainRecord`。不要把数据源当成创建资源。

## 查询条件与语义

- `KeyWord` 是过滤关键字，默认按 `%KeyWord%` 模式模糊匹配且不区分大小写；属性名是 `KeyWord`，不要按 API 参数名写成 `DomainName`。
- `SearchMode` 取 `LIKE` 或 `EXACT`：需要按域名精确匹配时显式选择 `EXACT`，需要模糊匹配时选择 `LIKE`，不要只靠关键字拼写猜测匹配行为。
- `GroupId` 限定域名分组，`ResourceGroupId` 限定资源组；不写入时对应条件不参与筛选，`GroupId` 缺省时默认查询全部域名。目标域名不属于该范围时不会被查出。
- `GroupId` 应使用已确认的分组 ID；只掌握组名关键字时，先用 `DATASOURCE::DNS::DomainGroups` 查询并核对返回的 `GroupId`，再传入本资源，决策见[域名分组查询](knowledge://clouds/aliyun/products/dns/dns-domain-groups-query.md)。
- `Starmark` 是 Boolean，JSON 中写 `true` / `false`，不要写成字符串。
- `RefreshOptions` 取 `Always` 或 `Never`，控制资源栈更新时是否重新查询；官方默认行为为 `Never`，需要每次更新反映最新存量时才显式选择 `Always`。
- `Lang` 只影响返回语言类型；官方文档未列出允许值，设置前查询目标官方 schema。

## 输出与空结果排查

- 可用输出为 `DomainIds` 与 `Domains`：前者是命中域名的 ID 集合，后者是同一次查询的域名详情列表；两者来自同一组过滤条件，不要假设来自不同范围。
- `Domains` 中常见详情字段包括 `DomainName`、`DomainId`、`DnsServers`；完整返回字段见官方 schema，不要把常见字段当作完整枚举。
- 无命中域名时得到空集合，表示当前账号与过滤条件下没有匹配域名，不应视为模板语法错误，也不要为消除空结果而改写资源类型或引用表达式。
- 排查顺序：先核对账号下确实存在托管域名；再核对 `GroupId`/`ResourceGroupId` 范围是否包含目标域名；然后核对关键字拼写、大小写假设与 `SearchMode`；最后核对引用的输出属性拼写。
- 离线模板校验不能证明账号中存在匹配域名，也不能证明调用方具备运行时查询权限；这两项属于部署后核对。

依据：[DATASOURCE::DNS::Domains](https://help.aliyun.com/zh/ros/developer-reference/datasource-dns-domains)。

## 易错边界

- 把只读查询写成 `ALIYUN::DNS::Domain` 会新增托管资源；需要修改域名归属时也应先确认目标操作，而不是用数据源完成变更。
- 输出属性名按官方摘要为 `DomainIds`、`Domains`，不要臆造 `DomainList`、`Ids` 等名称；`DomainIds` 为复数拼写。
- `SearchMode`、`RefreshOptions` 的取值大小写按允许值原文写入；未写入的过滤条件不参与筛选，不应把默认行为误解为隐式过滤。
