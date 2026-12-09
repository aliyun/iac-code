# DATASOURCE::DNS::Domains（已有域名列表查询）详解

返回主文档：[云解析 DNS（公网权威解析）](knowledge://clouds/aliyun/products/dns/dns.md)。

`DATASOURCE::DNS::Domains` 是只读数据源：查询当前账号云解析 DNS 中已有的域名列表，可按关键字、域名分组、资源组过滤。它不注册、不托管、不修改域名，也不创建实例；属性表、输出属性与完整 ROS JSON 示例见主文档对应章节。本页只覆盖模板生成与离线校验，不验证域名库存、账号权限、部署结果或运行时健康。

## 查询前提

- 账号下已存在托管在云解析 DNS 的域名；数据源只读取已有数据，查询不会使未托管的域名出现。账号下尚无域名且需要新增托管时，先用 `ALIYUN::DNS::Domain`。
- 查询范围默认为账号下全部域名；写入 `Properties.GroupId` 或 `Properties.ResourceGroupId` 时，结果限定在对应分组或资源组内。
- 离线校验只能确认模板可解析、属性合法、引用目标存在；不能证明账号中存在匹配域名，也不能证明调用方具备查询权限。

## 条件语义与输出的对应关系

- `SearchMode` 取 `LIKE` 时按 `%KeyWord%` 模糊匹配，关键字不区分大小写。需要按域名精确搜索时，显式设置 `SearchMode: EXACT`。
- `RefreshOptions` 控制资源栈更新时是否重新查询数据源：`Never` 表示更新时不刷新（默认），`Always` 表示更新时刷新。
- 可用输出属性为 `DomainIds` 与 `Domains`：`DomainIds` 是查询到的域名 ID 集合，`Domains` 是同一次查询的域名详情集合。核对时可将两者对照检查是否指向同一批域名；可用 `Domains` 项内的 `DomainId` 对照 `DomainIds`，其余详情字段见官方返回数据表。模板通过 `Fn::GetAtt` 取 `Domains` 后再访问列表项字段。

## 输出核对方法（条件 → 输出逐项核对）

1. 确认前提：目标域名确实托管在该账号下；写入了 `GroupId` / `ResourceGroupId` 时，确认目标域名属于该分组或资源组。
2. 按条件核对过滤行为：按 `SearchMode` 核对命中域名是否满足关键字，写入 `GroupId` 或 `ResourceGroupId` 时再核对分组或资源组。
3. 核对输出表达式：`Fn::GetAtt` 第一元素为已声明的数据源逻辑 ID（不能是参数或伪参数），第二元素属于 `DomainIds` / `Domains`；输入 `Ref` 指向已声明参数。语义层面，`DomainIds` 应是满足上述条件的域名 ID 集合，可与 `Domains` 中的域名对照检查。预期命中的域名缺失时，先核对关键字拼写、大小写假设与分组/资源组范围，再核对域名是否托管在本账号。部署后可将输出与账号下实际域名列表核对；运行时核对不在本页验证范围内。
4. 空集合处理：无命中域名时得到空集合，应先核对账号存量与过滤条件，不要把空结果当作模板语法错误，也不要用放宽校验或改写用户指定命名、引用的方式“修复”。

## 常见错误与重试

- 不要把只读查询写成 `ALIYUN::DNS::Domain`（后者是新增托管域名）；过滤关键字的属性名是 `KeyWord`，不要凭 API 参数臆造 `DomainName` 等过滤属性。
- 输出属性名按官方摘要为 `DomainIds`、`Domains`，不要臆造 `DomainList`、`Ids` 等输出名；`DomainIds` 为复数拼写。
- `Starmark` 是 Boolean，JSON 中写 `true` / `false`，不要写成字符串；枚举属性 `SearchMode`、`RefreshOptions` 的取值大小写按允许值原文写入。
- 引用校验失败时，先核对 `Fn::GetAtt` 的目标是已声明的资源逻辑 ID、属性拼写与所属层级，再修正重试；不要原样重复提交同一错误模板。
- 用户指定的资源逻辑 ID、参数名与输出名逐字保留，`Ref` / `Fn::GetAtt` 使用这些 ID（通用规则见主文档）。

## 来源

https://help.aliyun.com/zh/ros/developer-reference/datasource-dns-domains
