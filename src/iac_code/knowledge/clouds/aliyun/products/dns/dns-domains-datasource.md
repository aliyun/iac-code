# 查询账号已有域名（DATASOURCE::DNS::Domains）

相关专题：[域名接入托管与分组管理](knowledge://clouds/aliyun/products/dns/dns-domain-onboarding.md)、[维护公网权威解析记录](knowledge://clouds/aliyun/products/dns/dns-domain-records.md)。

## 何时采用

账号下已有托管在云解析 DNS 的域名，需要在模板中按关键字、分组或资源组只读查询域名列表与域名 ID 集合，供核对或后续步骤引用。它不注册、不托管、不修改域名，也不创建实例：新增托管用 `ALIYUN::DNS::Domain`，添加记录用 `ALIYUN::DNS::DomainRecord`。

## 依赖与前提

- 账号下已存在托管域名；数据源只读取已有数据，查询不会让未托管的域名出现。
- 查询范围默认是账号下全部域名；写入 `GroupId` 或 `ResourceGroupId` 后，结果限定在对应分组或资源组内，目标域名须属于该范围。
- 结果反映查询时账号的实际状态；离线校验只能确认模板可解析、属性合法、引用目标存在，不能证明存在匹配域名或调用方具备查询权限。

## 会改变查询结果的约束

- **关键字匹配**：`KeyWord` 官方描述为 `%KeyWord%` 包含式匹配，取值不区分大小写；`SearchMode` 允许值 `LIKE` / `EXACT`。摘要未展开两者的组合语义与未写入时的默认模式，需要精确匹配时显式写 `EXACT` 并按目标官方 schema 核对，不假设默认模式。
- **过滤属性全部可选**：未写入的条件不参与筛选。`GroupId`（分组 ID）、`ResourceGroupId`（资源组 ID）、`Lang`（返回信息语言，允许取值摘要未给出，需要时查官方 schema）、`Starmark`（Boolean，是否查询星标信息，JSON 中写 `true`/`false` 而不是字符串）。
- **刷新策略**：`RefreshOptions` 允许值 `Always` / `Never`，`Never` 表示资源栈更新时不重新查询。是否写入按需要决定，不主动补默认值。
- 只写用户要求或过滤所需的属性，其余可选属性与默认值不主动补齐。

## 输出与排查顺序

可用输出属性是 `DomainIds`（命中域名的 ID 集合）与 `Domains`（同一次查询的域名详情集合）。`Domains` 列表项的子字段名与嵌套结构摘要未展开，需要引用项内字段时查目标官方 schema（如 GetResourceType），不凭 `DescribeDomains` 等 API 返回字段推断 ROS 输出层级。

命中结果不符合预期时按这个顺序定位：

1. **前提**：目标域名确实托管在该账号下；写了 `GroupId` / `ResourceGroupId` 时确认域名属于该范围。
2. **过滤行为**：命中域名应包含关键字（不区分大小写）；`SearchMode` 的语义按官方 schema 核对。
3. **表达式**：`Fn::GetAtt` 第一元素是已声明的数据源逻辑 ID（不能是参数或伪参数），第二元素属于 `DomainIds` / `Domains`；输入 `Ref` 指向已声明参数。
4. **空集合**：无命中时得到空集合，先核对账号存量与过滤范围，不要把空结果当作模板语法错误，也不要用放宽校验或改写指定命名、引用的方式“修复”。

两个输出之间的逐项对应关系官方摘要未定义；发现不一致时先查目标官方 schema 确认输出定义，再排查查询条件。部署后可将输出与账号实际域名列表核对，运行时核对不在本页范围内。

## 易错边界

- 不要把只读查询写成 `ALIYUN::DNS::Domain`（后者新增托管域名）。
- 过滤属性名是 `KeyWord`，不要凭 API 参数臆造 `DomainName` 等过滤属性。
- 输出名是 `DomainIds`（复数拼写）与 `Domains`，不要臆造 `DomainList`、`Ids`。
- 枚举属性 `SearchMode`、`RefreshOptions` 的取值按允许值原文大小写写入。

## 局部写法

```yaml
Resources:
  <数据源逻辑ID>:
    Type: DATASOURCE::DNS::Domains
    Properties:
      KeyWord: {Ref: <关键字参数名>}
Outputs:
  <输出名>:
    Value:
      Fn::GetAtt: [<数据源逻辑ID>, DomainIds]
```

## 来源

https://help.aliyun.com/zh/ros/developer-reference/datasource-dns-domains
