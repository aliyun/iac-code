# 云解析 DNS（公网权威解析）

阿里云云解析 DNS 为域名提供公网权威解析：域名托管到云解析的权威 NS 后，通过解析记录把主机记录映射到 IP、目标域名或文本等解析值；全局流量管理（GTM）则在实例下用地址池与访问策略做多地址调度。本页说明如何用 ROS（`ROSTemplateFormatVersion: "2015-09-01"`）模板声明这些资源。本页知识用于模板生成与离线校验，不验证资源库存、账号权限、部署结果或运行时健康。

## 资源选型与关系

- **已托管域名添加解析记录**：直接使用 `ALIYUN::DNS::DomainRecord`。域名通过输入参数传入（如 `Ref` 域名参数），无需重复创建托管域、注册域名或购买 DNS 套餐。每条 ROS 逻辑资源对应一条解析记录；多条记录声明多个资源。
- **新域名接入托管**：声明 `ALIYUN::DNS::Domain`（见下文）；已在云解析托管的域名不要重复声明。
- **新购付费解析实例**：使用 `ALIYUN::DNS::Instance`（见下文）；仅添加解析记录不需要购买。
- **查询账号下已有域名（只读）**：使用数据源 `DATASOURCE::DNS::Domains`（见下文及细节页）查询当前账号云解析中已有的域名列表与域名 ID 集合，不创建、不修改域名，也不需要新购实例；适用前提是账号下已存在待查询的域名。
- **多地址负载均衡与故障切换**：在已有 GTM 实例下使用 `ALIYUN::DNS::AddressPool`（地址池）与 `ALIYUN::DNS::AccessStrategy`（访问策略）。两类资源都通过 `Properties.InstanceId` 归属同一已有 GTM 实例，本身不创建实例；访问策略通过 `Properties.DefaultAddrPool[].Id`、`Properties.FailoverAddrPool[].Id` 引用地址池的 `AddrPoolId`。字段约束与最小场景见下文及细节页。如需新建 GTM 实例，先查官方 ROS DNS 资源清单确认实例资源类型，不凭 API 名推断。
- **生效边界**：模板创建成功不等于解析已生效。实际生效依赖域名所有权、注册商处的权威 NS 委派、与已有同名记录的冲突以及套餐允许的 TTL；解析传播完成无法由模板本身证明。

## ALIYUN::DNS::DomainRecord（公网权威解析记录）

一条逻辑资源在 `DomainName` 下创建一条记录。Properties 层属性（据官方 ROS 原始属性表逐项核对）：

| 属性 | 类型 | 必须 | 允许更新 | 说明与约束 |
| --- | --- | --- | --- | --- |
| `DomainName` | String | 是 | 否 | 已在云解析 DNS 托管的域名（不含主机记录部分），通常 `Ref` 域名参数。 |
| `RR` | String | 是 | 是 | 主机记录，相对于 `DomainName`。解析根域时填 `@`，不能留空（官方说明：要解析 `@.example.com`，主机记录填 `@` 而不是空）；子域名填对应前缀。 |
| `Type` | String | 是 | 是 | 解析记录类型，常见如 A、CNAME、TXT、MX；完整取值见官方“解析记录类型格式”文档。 |
| `Value` | String | 是 | 是 | 记录值，为该记录类型所需的一个字符串。 |
| `Priority` | Integer | 否 | 是 | MX 记录必填。当前 ROS schema 的范围约束为 1–10，数值越小优先级越高。 |
| `TTL` | Integer | 否 | 是 | 记录缓存时间，单位为秒，ROS schema 范围为 1–86400，默认 600 秒。实际可选下限受域名绑定套餐限制。 |
| `Line` | String | 否 | 是 | 解析线路；官方默认值 `default`（默认线路），需要默认线路时也可显式写 `default`。 |

要点与易错差异：

- CNAME 的 `Value` 是目标域名，不是带协议与路径的 URL；避免同一 `RR` 下 CNAME 与其他类型记录冲突，添加前确认没有同名冲突记录。
- TXT 保存业务提供的原始文本，保留等号、空格等实际字符，不要擅自增删引号、转义或裁剪改写。
- `DomainName` 不允许更新。ROS 支持更新 `RR`、`Type`、`Value`、`TTL`、`Line` 和 `Priority`。
- 需要特定 TTL 时显式写入，否则不主动补齐默认值；套餐允许的 TTL 下限影响实际生效。
- 修改已有模板时，保持其他记录的 `RR`、`Type`、`Value`、`TTL`、`Line` 与既有输出绑定不变；记录类型约束只适用于本次涉及的记录，不据此删除模板中的其他资源。

可引用输出：`Fn::GetAtt` 取 `RecordId`（所创建解析记录的 ID），用于核对创建的记录；不能用输入域名替代。

最短局部示例（占位符需替换，非完整模板；仅列必填属性，其余按用户要求补充）：

```yaml
Resources:
  <记录逻辑ID>:
    Type: ALIYUN::DNS::DomainRecord
    Properties:
      DomainName: {Ref: <域名参数名>}
      RR: <主机记录>
      Type: <记录类型>
      Value: {Ref: <记录值参数名>}
Outputs:
  <输出名>:
    Value:
      Fn::GetAtt: [<记录逻辑ID>, RecordId]
```

来源：[ALIYUN::DNS::DomainRecord](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-domainrecord)（英文版：https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-dns-domainrecord）。

## ALIYUN::DNS::Domain（新托管域名）

仅在需要把域名新增到云解析托管时使用；已有托管域名直接传参数，不要重复声明。Properties：`DomainName`（String，必填，不可更新）、`GroupId`（String，可选，域名分组 ID）、`ResourceGroupId`（String，可选，资源组 ID）、`Tags`（List，可选，最多 20 个标签）。

可引用输出（`Fn::GetAtt`）：`DomainId`、`DomainName`、`GroupId`、`GroupName`、`PunyCode`（仅中文域名返回）、`DnsServers`（域名在解析系统中的 DNS 列表）、`Arn`。同模板内新建域名再添加记录时，记录的 `DomainName` 可用 `Fn::GetAtt` 取该资源的 `DomainName`。注意：把注册商处的 NS 委派改为 `DnsServers` 是模板之外的操作，模板无法完成或验证委派。

来源：[ALIYUN::DNS::Domain](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-domain)。

## ALIYUN::DNS::Instance（付费解析实例）

用于新购云解析付费实例；为已托管域名添加解析记录不需要声明该资源。必填属性：`DomainNumbers`（Integer，1–100）、`DNSSecurity`（String，`no`/`basic`/`advanced`）、`Version`（String，`version_personal`/`version_enterprise_basic`/`version_enterprise_advanced`/`version_cached_basic`，创建后只支持升级）、`Period`（Integer，实时 ROS schema 描述中，`PeriodUnit` 为 `Year` 时取 1、2，为 `Month` 时取 1、2、3、6）、`PeriodUnit`（String，`Year`/`Month`）。可选属性含 `RenewalStatus`（`AutoRenewal`/`ManualRenewal`）、`Domain`（绑定域名，多个用英文逗号分隔）、`InstanceType`（`HostedPublicZone`/`CachedPublicZone`）。可引用输出：`Fn::GetAtt` 的 `InstanceId`。

来源：[ALIYUN::DNS::Instance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-instance)。

## DATASOURCE::DNS::Domains（查询账号下已有域名，数据源）

适用场景：账号下已有托管在云解析 DNS 的域名，需要在模板中按关键字等条件只读查询域名列表与域名 ID 集合，供核对或后续步骤引用。该数据源只做查询，不创建、修改或删除域名（新增托管用 `ALIYUN::DNS::Domain`，添加解析记录用 `ALIYUN::DNS::DomainRecord`），也不购买 `ALIYUN::DNS::Instance`。查询前提与结果边界：查询范围是当前账号（及调用凭证权限）下已存在的域名，结果反映查询时账号的实际状态；账号下没有域名或没有命中过滤条件的域名时得到空集合，应先核对账号存量与过滤范围，而不是改写引用或放宽校验。模板离线校验通过不证明账号中存在匹配域名、调用方具备查询权限或运行时健康。

Properties 层属性（据官方 ROS 属性摘要逐项核对，全部可选；未写入的过滤条件不参与筛选）：

| 属性 | 类型 | 必须 | 说明与约束 |
| --- | --- | --- | --- |
| `KeyWord` | String | 否 | 搜索关键字，模糊搜索按 `%KeyWord%` 匹配，关键字不区分大小写。 |
| `SearchMode` | String | 否 | 搜索模式，`LIKE` 为模糊搜索，`EXACT` 为精确搜索。需要指定匹配行为时显式设置。 |
| `GroupId` | String | 否 | 域名分组 ID；不指定时默认查询全部域名。 |
| `ResourceGroupId` | String | 否 | 资源组 ID，用于按资源组过滤。 |
| `Lang` | String | 否 | 返回信息的语言类型；当前 ROS schema 未列出允许值。 |
| `Starmark` | Boolean | 否 | 是否查询域名的星标（starmark）信息；JSON 中写布尔值 `true` / `false`，不是字符串。 |
| `RefreshOptions` | String | 否 | 资源栈更新时数据源的刷新策略，`Always` 表示资源栈更新时刷新数据源，`Never` 表示不刷新，默认为 `Never`。 |

按最小属性集规则，仅写入用户要求或过滤所需的属性（如下例只写 `KeyWord`），其余可选属性与默认值不主动补齐。

可引用输出（`Fn::GetAtt`，被取属性的目标必须是已声明的该数据源资源，不能是参数或伪参数）：

- `DomainIds`：查询到的域名 ID 集合。
- `Domains`：同一次查询的域名详情列表，官方返回数据表列出了详情字段，包括 `DomainName`、`DomainId` 和 `DnsServers`。模板先取 `Domains`，再从列表中读取详情字段。

输出属性名以官方摘要为准，不要按类型名臆造 `DomainList`、`Ids` 等名称（`DomainIds` 为复数拼写）；过滤属性名是 `KeyWord`，不要凭 API 参数臆造 `DomainName` 等过滤属性。

条件与输出的对应核对：`KeyWord`、`SearchMode`、`GroupId`、`ResourceGroupId` 等查询条件决定命中集合，`DomainIds` 与 `Domains` 来自同一次查询。核对顺序：先确认环境前提（账号下已有域名；指定分组或资源组时，目标域名须属于该范围），再按条件核对命中域名是否满足关键字与范围限制，最后离线核对每个表达式——`Fn::GetAtt` 第一元素为已声明的数据源逻辑 ID、第二元素属于 `DomainIds` / `Domains`，输入 `Ref` 指向已声明参数。比较两个输出时使用域名 ID 核对，无需依赖两个列表的排序。分步核对方法与常见错误见细节页：

- 数据源详解：[DATASOURCE::DNS::Domains 详解](knowledge://clouds/aliyun/products/dns/dns-domains-datasource.md)

完整原生 ROS JSON 示例（场景：账号下已有托管域名，按调用方提供的关键字查询域名列表并输出域名 ID 集合。所有参数由调用方提供、不设默认值；仅声明本例使用的资源、属性与输出，每个资源都明示 `Properties`）：

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryKeyWord": {
      "Type": "String"
    }
  },
  "Resources": {
    "Primary": {
      "Type": "DATASOURCE::DNS::Domains",
      "Properties": {
        "KeyWord": {
          "Ref": "PrimaryKeyWord"
        }
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Value": {
        "Fn::GetAtt": ["Primary", "DomainIds"]
      }
    }
  }
}
```

示例说明：参数 `PrimaryKeyWord`（String）由调用方提供搜索关键字，资源 `Properties.KeyWord` 通过 `Ref` 引用该参数；`KeyWord` 本身可选，本例因任务要求显式写入，其余可选过滤属性与 `RefreshOptions` 不主动补齐。资源逻辑 ID `Primary` 与输出名 `PrimaryResult` 为本例指定命名，按用户要求生成时逐字保留，不得改名、添加后缀或用其他名称替代；输出 `PrimaryResult` 用 `{"Fn::GetAtt": ["Primary", "DomainIds"]}` 取已声明资源 `Primary` 的 `DomainIds`，即命中域名的 ID 集合。本例未声明其他资源、条件或输出；用户另有要求时按任务补充，并保留其指定命名与引用表达式。适用条件：账号下已有托管域名且只需只读查询；若还需新增托管域名或解析记录，另按上文对应资源声明。

来源：[DATASOURCE::DNS::Domains](https://help.aliyun.com/zh/ros/developer-reference/datasource-dns-domains)。

## 参数与控制台关联属性

- `AssociationProperty` 与 `AssociationPropertyMetadata` 写在 `Parameters` 下对应参数的定义内，与 `Type` 同级；不属于 `Resources`，也不是模板顶层 `Metadata`。
- 域名输入参数可设置 `AssociationProperty: ALIYUN::DNS::Domain::ValidateDomain`（官方说明：检验 DNS 域名可用性）；其 `AssociationPropertyMetadata` 支持 `RegionId`（地域 ID，默认为资源栈所属地域）与 `DomainType`（域名类型）。普通文本参数使用 `AssociationProperty: String`。
- 参数是否带默认值、类型与校验元数据按任务要求逐项写入；不主动添加任务未要求的默认值或元数据。

来源：[DNS 资源](https://help.aliyun.com/zh/ros/dns-resources)。

## GTM：ALIYUN::DNS::AddressPool 与 ALIYUN::DNS::AccessStrategy

`ALIYUN::DNS::AddressPool` 在已有 GTM 实例下创建地址池：一组同类型地址（IPv4、IPv6 或域名）加负载均衡策略；`ALIYUN::DNS::AccessStrategy` 为同一实例新增访问策略，按访问来源选择默认地址池，并可在默认池不可用时切换到故障转移地址池。

- AddressPool 必填：`InstanceId`、`Name`、`Type`（`IPV4`/`IPV6`/`DOMAIN`）、`LbaStrategy`（`ALL_RR`/`RATIO`）、`Addr`（列表，1–50 项）。可引用输出：`Fn::GetAtt` 取 `AddrPoolId`。
- AccessStrategy 必填：`InstanceId`、`StrategyName`、`StrategyMode`（`GEO`/`LATENCY`）、`DefaultAddrPoolType`（`IPV4`/`IPV6`/`DOMAIN`）、`DefaultMinAvailableAddrNum`（Integer，1–400）、`DefaultAddrPool`（列表，1–100 项）。可引用输出：`Fn::GetAtt` 取 `StrategyId`。
- 资源关系：两类资源的 `Properties.InstanceId` 指向同一 GTM 实例；策略的 `Properties.DefaultAddrPool[].Id` / `Properties.FailoverAddrPool[].Id` 填地址池 ID，模板内用 `Fn::GetAtt` 取已声明地址池资源的 `AddrPoolId`。`DefaultAddrPoolType` / `FailoverAddrPoolType` 应与所引用地址池的 `Type` 一致。
- 输出属性名是 `AddrPoolId` 与 `StrategyId`，不要按资源类型名臆造 `AddressPoolId`、`AccessStrategyId`、`PoolId` 等属性名。

选型与条件约束：

- 负载均衡策略：`ALL_RR` 返回全部地址，`RATIO` 按权重返回地址。属性分属两个资源，选 `RATIO` 时在对应层级提供权重：`AddressPool` 用 `Properties.LbaStrategy`，配套地址权重 `Properties.Addr[].LbaWeight`；`AccessStrategy` 用 `Properties.DefaultLbaStrategy` / `Properties.FailoverLbaStrategy`，配套池引用权重 `Properties.DefaultAddrPool[].LbaWeight` / `Properties.FailoverAddrPool[].LbaWeight`。
- `StrategyMode`：`GEO` 基于地理位置，`LATENCY` 基于访问延时；该属性不允许更新。
- 故障切换池可选：`FailoverAddrPool`、`FailoverAddrPoolType`、`FailoverMinAvailableAddrNum` 在 ROS 文档中均标为可选；启用故障切换时三者成套配置（池列表、类型、最小可用地址数），约束与默认池对应项一致。文档未给出显式条件必填规则，存疑时查询目标官方 schema。
- 健康检查是地址池的可选能力（`MonitorStatus`、`ProtocolType`、`Interval`、`Timeout`、`EvaluationCount`、`IspCityNode`、`MonitorExtendInfo`），按需启用，且这些属性均不允许更新。
- ROS 层级与写法以官方资源 schema 为准，不得凭 API/SDK 参数名推断：`Addr` 列表项的地址字段名是 `Addr`（不是 `Address`），`AttributeInfo` 是 Map（不是 JSON 字符串），枚举为大写 `IPV4`（部分 GTM API 文档写作 `Ipv4`），不能混用。官方示例参数的描述文字可能沿用 API 风格措辞（如负载均衡描述写作 RoundRobin/Weighted），但属性表与 `AllowedValues` 才是权威取值（`ALL_RR`/`RATIO`）。

最小使用场景：在一个**已有 GTM 实例**上（实例 ID 通过参数传入）创建一个地址池和一条访问策略，策略的默认地址池引用该地址池，输出策略 ID。最短局部示例（占位符，非完整模板；Integer 属性实际写入时用 JSON/YAML 数字）：

```yaml
Resources:
  <地址池逻辑ID>:
    Type: ALIYUN::DNS::AddressPool
    Properties:
      InstanceId: {Ref: <GTM实例ID参数名>}
      Name: <地址池名称>
      Type: <IPV4|IPV6|DOMAIN>
      LbaStrategy: ALL_RR
      Addr:
        - Addr: <地址值>
          AttributeInfo: <地址属性信息Map>
          Mode: <SMART|ONLINE|OFFLINE>
  <访问策略逻辑ID>:
    Type: ALIYUN::DNS::AccessStrategy
    Properties:
      InstanceId: {Ref: <GTM实例ID参数名>}
      StrategyName: <策略名称>
      StrategyMode: <GEO|LATENCY>
      DefaultAddrPoolType: <与所引用地址池Type一致>
      DefaultMinAvailableAddrNum: <整数，1–400>  # 必填，最小场景也必须提供
      DefaultAddrPool:
        - Id:
            Fn::GetAtt: [<地址池逻辑ID>, AddrPoolId]
Outputs:
  <输出名>:
    Value:
      Fn::GetAtt: [<访问策略逻辑ID>, StrategyId]
```

完整字段表、嵌套列表项与健康检查约束见细节页：

- 地址池：[ALIYUN::DNS::AddressPool 详解](knowledge://clouds/aliyun/products/dns/dns-address-pool.md)
- 访问策略：[ALIYUN::DNS::AccessStrategy 详解](knowledge://clouds/aliyun/products/dns/dns-access-strategy.md)

## 模板编写与引用规则（通用）

- **逻辑 ID 保留**：用户明确指定的资源逻辑 ID 必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。
- **Ref**：可以引用已声明的资源、已声明的参数或支持的 ROS 伪参数。
- **Fn::GetAtt**：只能获取已声明资源的合法属性（如本页列出的 `RecordId`、`AddrPoolId`、`StrategyId`）；不能把参数或伪参数作为被取属性的资源。两个运算符的合法目标不同，分别核对，不要混用同一组目标。
- **最小属性集**：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值（如 TTL 600、Line `default`）；用户明确要求写入的值即使等于服务默认值也要显式写入对应属性。可选能力可以介绍，但需说明启用条件。
- **未确认字段**：任务必需但取值、层级或枚举未确认的字段，查询目标官方资源 schema（如 ROS 控制台资源类型页或 GetResourceType）；无法确认时在交付中说明。不得凭字段名或 API/SDK 参数推断 ROS 层级。
- **保留无关内容**：修改已有模板时，保留用户指定的命名与未授权改动的部分，包括其他记录的属性与输出绑定。
- **离线校验**：至少包括模板可解析、必填属性齐全、枚举拼写与允许值一致、列表长度与整数范围满足约束、`Ref` / `Fn::GetAtt` 目标存在且属性合法。校验失败时先核对字段层级与引用目标再修复，不得放宽校验或改写用户指定的命名与引用。

## 查询顺序与重试

1. 先读本页与对应细节页；已覆盖字段直接采用，并核对适用条件。
2. 本页未覆盖的字段、未展开的取值（如 `AccessStrategy` 的线路代码、`AddressPool` 的 `AttributeInfo` 键名）或疑似版本差异，查询下方官方 ROS 资源文档/schema；无法确认时在结果中说明，不要臆造属性名或枚举。
3. 校验失败时，先核对属性拼写、所属层级（Properties 与列表项）、枚举大小写与必填集合，再修正重试；不要原样重复提交同一错误模板。

## 官方来源

- DomainRecord：https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-domainrecord ；https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-dns-domainrecord
- Domain：https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-domain
- Instance：https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-instance
- Domains 数据源：https://help.aliyun.com/zh/ros/developer-reference/datasource-dns-domains
- AddressPool：https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-addresspool ；https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-dns-addresspool
- AccessStrategy：https://help.aliyun.com/zh/ros/developer-reference/aliyun-dns-accessstrategy ；https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-dns-accessstrategy
- DNS 资源列表与关联属性：https://help.aliyun.com/zh/ros/dns-resources
