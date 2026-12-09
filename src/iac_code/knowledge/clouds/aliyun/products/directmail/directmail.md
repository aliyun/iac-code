# 邮件推送（DirectMail）ROS 参考

本页位置：`knowledge://clouds/aliyun/products/directmail/directmail.md`。适用于在阿里云 ROS 模板中创建邮件推送发信域名（`ALIYUN::DirectMail::Domain`）、查询已有域名信息（`DATASOURCE::DirectMail::Domain`）并把域名属性用作模板输出，支撑模板生成与离线校验。字段依据离线官方资源目录与 `GetResourceType` 属性摘要整理，来源见文末；未覆盖字段、取值范围或版本差异应查询目标官方 schema 确认，不得臆造。本页不宣称域名归属、DNS 解析生效、账号权限、库存、部署或运行时健康已验证。

本页同时覆盖 `ALIYUN::DirectMail::Ipfilter`（IP 白名单过滤条目）的输入约束、返回值与一个完整 ROS JSON 示例，见对应资源小节；域名类资源的共用返回值列表不适用于该资源。相关字段同样依据离线官方摘要整理，来源见文末，仅支撑模板生成与离线校验。

本页另覆盖 `DATASOURCE::DirectMail::Domains`（发信域名列表数据源）的查询条件、列表类输出与一个完整 ROS JSON 示例，见对应资源小节：在账号下已存在发信域名的前提下查询域名列表，可用输出为 `DomainIds`、`Domains` 两项列表类字段，域名类资源的共用返回值列表不适用于该资源。相关字段同样依据离线官方摘要整理，来源见文末，仅支撑模板生成与离线校验。

本页另覆盖 `DATASOURCE::DirectMail::Ipfilters`（IP 白名单过滤条目列表数据源）的查询约束、列表类输出与一个完整 ROS JSON 示例，见对应资源小节：在账号下已存在 IP 白名单过滤条目的前提下查询条目列表，可用输出为 `IpfilterIds`、`Ipfilters` 两项列表类字段，区别于创建资源 `ALIYUN::DirectMail::Ipfilter` 的 3 项返回值；域名类资源的共用返回值列表与 `DATASOURCE::DirectMail::Domains` 的输出列表均不适用于该资源。相关字段同样依据离线官方摘要整理，来源见文末，仅支撑模板生成与离线校验。

## 资源导航

| 资源类型 | 用途 |
| --- | --- |
| `ALIYUN::DirectMail::Domain` | 创建发信域名 |
| `DATASOURCE::DirectMail::Domain` | 按域名 ID 查询已存在发信域名的信息，不创建域名 |
| `DATASOURCE::DirectMail::Domains` | 查询账号下已存在发信域名的列表（列表数据源），不创建域名 |
| `ALIYUN::DirectMail::Ipfilter` | 创建 IP 白名单过滤条目，把指定 IP 地址加入白名单 |
| `DATASOURCE::DirectMail::Ipfilters` | 查询账号下已存在 IP 白名单过滤条目的列表（列表数据源），不创建条目 |

相关页面（共享 Wiki）：[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)（常用函数、条件部署等通用写法）；[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)（`AssociationProperty`、`Label`、参数分组）。

## 资源关系与典型场景

- 数据源查询依赖目标域名已存在，分两种情形：
  - 查询同一模板新建的域名：数据源 `Properties.DomainId` 用 `{"Fn::GetAtt": ["<域名资源逻辑ID>", "DomainId"]}` 引用域名资源，既提供取值又建立隐式依赖（先创建域名，再执行查询）。
  - 查询模板外已有域名：`DomainId` 由调用方通过参数传入，如 `{"Ref": "<域名ID参数名>"}`。
- 典型场景：创建发信域名 → 数据源按 `DomainId` 查询 → 查询结果作为模板输出。资源 → 数据源 → 输出链路上，每个 `Fn::GetAtt` 的属性名都应在对应资源的[共用返回值](#共用返回值)列表中逐项对照核实。
- 易错点：数据源的必填查询输入是 `DomainId` 而非 `DomainName`；数据源本身不创建域名。
- `ALIYUN::DirectMail::Ipfilter` 是独立的 IP 白名单过滤条目资源：输入 `IpAddress` 由调用方提供（字面量或 `Ref` 引用参数），输出 `IpfilterId` 可直接作为模板输出；离线摘要未给出其对发信域名资源的依赖，不要凭字段名推断它需要 `DomainId` 或域名资源输出，详见下文资源小节。
- 列表查询场景：环境前提为账号下已存在发信域名，用 `DATASOURCE::DirectMail::Domains` 查询域名列表并输出 `DomainIds`（域名 ID 列表）与 `Domains`（域名列表）；列表中每个域名 ID 与 `DATASOURCE::DirectMail::Domain` 单查数据源的必填输入 `DomainId` 及其输出 `DomainId` 相互对应，形成“列表查询 → 选定 ID → 单查详情”的核对链路。该数据源自身输出仅这 2 项列表类字段，不适用域名类共用返回值列表；筛选字段与 `Domains` 列表项嵌套结构离线摘要未覆盖，须先查询官方 schema 确认，详见下文资源小节。
- IP 白名单列表查询场景：环境前提为账号下已存在 IP 白名单过滤条目（模板外已存在，或先由 `ALIYUN::DirectMail::Ipfilter` 创建），用 `DATASOURCE::DirectMail::Ipfilters` 查询条目列表并输出 `IpfilterIds`（条目 ID 列表）与 `Ipfilters`（条目信息列表）；列表中每个 ID 与创建资源 `ALIYUN::DirectMail::Ipfilter` 的返回值 `IpfilterId` 相互对应，形成“列表查询 → 选定 ID → 条目核对”的链路。该数据源自身不创建条目，输出仅这 2 项列表类字段；筛选字段与 `Ipfilters` 列表项嵌套结构离线摘要未覆盖，须先查询官方 schema 确认，详见下文资源小节。
- 易错点：`DATASOURCE::DirectMail::Ipfilters` 与 `DATASOURCE::DirectMail::Domains` 是查询不同对象的两个数据源，输出列表互不通用；本页多个示例复用相同的逻辑 ID、参数名与输出名，名称相同不代表资源类型可互换，`Type` 必须按查询对象逐字选择，不得把一个数据源的类型配上另一个数据源的输出属性。

最短局部示例（逻辑 ID、参数名、输出名均为占位符，实际生成时必须逐字替换为用户指定的名称）：

```json
{
  "Resources": {
    "<域名资源逻辑ID>": {
      "Type": "ALIYUN::DirectMail::Domain",
      "Properties": { "DomainName": { "Ref": "<域名参数名>" } }
    },
    "<数据源逻辑ID>": {
      "Type": "DATASOURCE::DirectMail::Domain",
      "Properties": { "DomainId": { "Fn::GetAtt": ["<域名资源逻辑ID>", "DomainId"] } }
    }
  },
  "Outputs": {
    "<输出名>": { "Value": { "Fn::GetAtt": ["<数据源逻辑ID>", "DomainId"] } }
  }
}
```

## ALIYUN::DirectMail::Domain（创建发信域名）

用途：创建邮件推送发信域名。属性完整路径为 `Resources.<逻辑ID>.Properties.<属性名>`：

| 属性 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `DomainName` | string | 是 | 域名名称。可为字面量，或通过 `Ref` 引用已声明的 String 参数。摘要未给出长度、格式等约束；需要精确校验规则时查询官方 schema。 |

离线摘要确认的输入属性仅 `DomainName`；任务需要其他属性时，先查询目标官方 schema 确认后再写入，不得凭印象添加。返回值见[共用返回值](#共用返回值)。

来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-directmail-domain#concept-f465378

## DATASOURCE::DirectMail::Domain（查询已有域名）

用途：按域名 ID 查询一个已存在的发信域名，本身不创建域名，常用于把域名信息作为模板输出。属性完整路径为 `Resources.<逻辑ID>.Properties.<属性名>`：

| 属性 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `DomainId` | string | 是 | 要查询的域名 ID，必须指向已存在的域名。同模板创建的域名可经 `Fn::GetAtt` 取其 `DomainId` 传入。 |
| `RefreshOptions` | string | 否 | 资源栈更新时数据源资源的刷新策略。AllowedValues：`Always`、`Never`；`Never` 表示栈更新时不刷新该数据源。`Always` 的完整刷新语义摘要未展开，以官方文档为准。 |

`RefreshOptions` 为可选能力：仅在用户要求或场景需要控制更新时的刷新行为时显式写入，不主动补默认值。返回值与 `ALIYUN::DirectMail::Domain` 完全相同，见[共用返回值](#共用返回值)。

来源：https://help.aliyun.com/zh/ros/developer-reference/datasource-directmail-domain

## DATASOURCE::DirectMail::Domains（查询发信域名列表）

用途：查询账号下已存在的发信域名列表，本身不创建域名。环境前提：目标账号下已有发信域名（模板外已存在，或先由 `ALIYUN::DirectMail::Domain` 创建）；返回的是列表，区别于 `DATASOURCE::DirectMail::Domain` 按单个 `DomainId` 的单查。查询结果取决于云端实际状态，本页仅支撑模板生成与离线校验，不宣称已验证云端查询结果。属性完整路径为 `Resources.<逻辑ID>.Properties.<属性名>`：

| 属性 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `RefreshOptions` | string | 否 | 资源栈更新时数据源资源的刷新策略。AllowedValues：`Always`、`Never`；`Never` 表示栈更新时不刷新该数据源。`Always` 的完整刷新语义摘要未展开，以官方文档为准。经 `Ref` 引用参数传入时，调用方提供的实参取值也须落在该 AllowedValues 内。 |

- `RefreshOptions` 为可选能力：仅在用户要求或场景需要控制更新时的刷新行为时显式写入，不主动补默认值；写入时取值必须落在 `Always`、`Never` 内。
- 离线摘要确认的输入属性仅可选 `RefreshOptions`，未确认必填输入；其他部署模式的条件必选项须依据该资源的官方定义核对后再写入。
- 按域名名称、状态等筛选条件缩小查询范围的输入属性未在离线摘要中覆盖：需要按条件筛选时，先查询目标官方 schema（ROS `GetResourceType` 或对应官方文档页）确认属性名、类型与取值约束后再写入；不得凭印象、API/SDK 参数或单查数据源字段推断列表数据源的筛选属性，不得臆造筛选参数或取值；默认返回范围以官方文档为准。

返回值（`Fn::GetAtt` 可取属性）共 2 项，均为列表类字段，与域名类资源的[共用返回值](#共用返回值) 18 项列表不同，不得混用：

- `DomainIds`：查询到的域名 ID 列表，常用于模板输出。逐字拼写为复数 `DomainIds`（不是单查数据源使用的单数 `DomainId`）；它是列表，不是单个 ID。
- `Domains`：查询到的域名信息列表。列表项内部字段与嵌套结构离线摘要未展开；需要取用列表项内字段时先查询目标官方 schema 确认完整属性路径，不得凭字段名、API 返回结构或 API/SDK 参数推断 ROS 层级，也不得假定其字段与共用返回值列表逐项相同。

与单查数据源的对应关系：`DomainIds` 中的每个 ID 与 `DATASOURCE::DirectMail::Domain` 的必填输入及返回值 `DomainId` 为同一发信域名标识，可相互对应，形成“列表查询 → 选定 ID → 单查详情”的核对链路：把列表中某个 ID 作为单查数据源的 `DomainId` 输入，再逐项核对该域名的详情输出（如共用返回值中的 `DomainId`、`DomainName`）与列表结果是否指向同一域名。这是字段层面的核对方法，用于模板输出核对，不代表已验证任何云端查询结果。

完整示例（以账号下已有发信域名为前提，查询发信域名列表并输出域名 ID 列表）：仅声明 `DATASOURCE::DirectMail::Domains` 一个资源，仅使用 `RefreshOptions` 属性与 `PrimaryResult` 一个输出。资源逻辑 ID `Primary`、参数名 `PrimaryRefreshOptions`、输出名 `PrimaryResult` 为本场景用户指定的名称，生成时逐字使用，不得改名、加后缀或用其他示例名称替代。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryRefreshOptions": {
      "Type": "String"
    }
  },
  "Resources": {
    "Primary": {
      "Type": "DATASOURCE::DirectMail::Domains",
      "Properties": {
        "RefreshOptions": { "Ref": "PrimaryRefreshOptions" }
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Value": { "Fn::GetAtt": ["Primary", "DomainIds"] }
    }
  }
}
```

示例说明与适用条件：

- `PrimaryRefreshOptions` 为 String 参数，不设置 `Default`，取值必须由调用方在部署时提供，且须落在 `RefreshOptions` 的合法值 `Always`、`Never` 内；本例按用户要求仅声明 String 类型，不主动添加未要求的参数元数据。
- `Resources.Primary` 显式给出 `Properties`，`Resources.Primary.Properties.RefreshOptions` 通过 `{"Ref": "PrimaryRefreshOptions"}` 引用该已声明参数。
- 输出 `PrimaryResult` 使用 `{"Fn::GetAtt": ["Primary", "DomainIds"]}` 取域名 ID 列表；`Primary` 是已声明资源，`DomainIds` 在上述 2 项返回值列表内。
- 适用场景：账号下已存在发信域名，按调用方提供的刷新策略查询域名列表并输出域名 ID 列表，供与单查数据源结果对应核对或后续引用。模板不添加其他资源、属性或输出；该限制来自本场景的用户要求，不是产品全局约束。本例名称仅在本场景逐字使用，其他任务按用户指定命名。
- 本例未写入筛选条件属性；需要筛选时先按上文规则查询官方 schema 确认字段，再按用户要求补充，不臆造参数值。
- 需要按开关参数条件化执行查询并同步控制输出时，沿用[条件资源与输出（通用模式）](#条件资源与输出通用模式)的最小完整骨架；是否条件化按用户要求选择，本例的无条件写法不是该资源的唯一合法形态。条件化时 `Properties` 仍须显式给出，仅按用户要求写入已确认属性（如 `RefreshOptions`），条件必填项依据官方资源定义核对，`<输出属性名>` 从其自身 2 项返回值中选取。

来源：https://help.aliyun.com/zh/ros/developer-reference/datasource-directmail-domains#concept-4e7cbf1

## ALIYUN::DirectMail::Ipfilter（IP 白名单过滤条目）

用途：创建邮件推送的 IP 过滤条目，把调用方提供的 IP 地址加入白名单（官方对 `IpAddress` 的定义为 "The whitelist IP address"）。属性完整路径为 `Resources.<逻辑ID>.Properties.<属性名>`：

| 属性 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `IpAddress` | string | 是 | 白名单 IP 地址。可为字面量，或通过 `Ref` 引用已声明的 String 参数。离线摘要未给出 IP 格式（IPv4/IPv6）、是否支持网段、数量上限等约束；需要精确校验规则时查询目标官方 schema，不得凭 API/SDK 参数推断 ROS 层级或取值。 |

离线摘要确认的输入属性仅 `IpAddress`；其他部署模式的条件必选字段须依据该资源的官方定义核对后再写入。该资源可独立声明，摘要未给出对 `ALIYUN::DirectMail::Domain` 的必填依赖或关联属性；组合使用时按用户要求编排，依赖关系以官方 schema 为准，不臆造引用关系。

返回值（`Fn::GetAtt` 可取属性）共 3 项，与域名类资源的[共用返回值](#共用返回值)列表不同，不得混用：

- `IpfilterId`：IP 过滤条目 ID，常用于模板输出。注意逐字拼写为 `IpfilterId`（不是 `IpFilterId`）。
- `IpAddress`：该条目的白名单 IP 地址。
- `CreateTime`：创建时间。

完整示例（创建单个 IP 白名单过滤条目并输出其 ID）：仅声明 `ALIYUN::DirectMail::Ipfilter` 一个资源，仅使用 `IpAddress` 属性与 `PrimaryResult` 一个输出。资源逻辑 ID `Primary`、参数名 `PrimaryIpAddress`、输出名 `PrimaryResult` 为本场景用户指定的名称，生成时逐字使用，不得改名、加后缀或用其他示例名称替代。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryIpAddress": {
      "Type": "String"
    }
  },
  "Resources": {
    "Primary": {
      "Type": "ALIYUN::DirectMail::Ipfilter",
      "Properties": {
        "IpAddress": { "Ref": "PrimaryIpAddress" }
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Value": { "Fn::GetAtt": ["Primary", "IpfilterId"] }
    }
  }
}
```

示例说明与适用条件：

- `PrimaryIpAddress` 为 String 参数，不设置 `Default`，取值必须由调用方在部署时提供；`Resources.Primary.Properties.IpAddress` 通过 `{"Ref": "PrimaryIpAddress"}` 引用该已声明参数。
- 输出 `PrimaryResult` 使用 `{"Fn::GetAtt": ["Primary", "IpfilterId"]}` 取新建条目的 ID；`Primary` 是已声明资源，`IpfilterId` 在上述 3 项返回值列表内。
- 适用场景：按调用方传入的 IP 地址创建一个 IP 白名单过滤条目并输出其 ID。模板不添加其他资源、属性或输出；该限制来自本场景的用户要求，不是产品全局约束。本例名称仅在本场景逐字使用，其他任务按用户指定命名。
- 需要按开关参数条件化创建该条目并同步控制输出时，改用[条件资源与输出（通用模式）](#条件资源与输出通用模式)中的最小完整骨架；是否条件化按用户要求选择，本例的无条件写法不是该资源的唯一合法形态。

来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-directmail-ipfilter#concept-c95b6af

## DATASOURCE::DirectMail::Ipfilters（查询 IP 白名单过滤条目列表）

用途：查询账号下已存在的 IP 白名单过滤条目列表，本身不创建条目。环境前提：目标账号下已有 IP 白名单过滤条目（模板外已存在，或先由 `ALIYUN::DirectMail::Ipfilter` 创建）；返回的是列表，区别于创建资源 `ALIYUN::DirectMail::Ipfilter` 创建单个条目。查询结果取决于云端实际状态，本页仅支撑模板生成与离线校验，不宣称已验证云端查询结果。属性完整路径为 `Resources.<逻辑ID>.Properties.<属性名>`：

| 属性 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `RefreshOptions` | string | 否 | 资源栈更新时数据源资源的刷新策略。AllowedValues：`Always`、`Never`；`Never` 表示栈更新时不刷新该数据源。`Always` 的完整刷新语义摘要未展开，以官方文档为准。经 `Ref` 引用参数传入时，调用方提供的实参取值也须落在该 AllowedValues 内。 |

- `RefreshOptions` 为可选能力：仅在用户要求或场景需要控制更新时的刷新行为时显式写入，不主动补默认值；写入时取值必须落在 `Always`、`Never` 内。
- 离线摘要确认的输入属性仅可选 `RefreshOptions`，未确认必填输入；其他部署模式的条件必选项须依据该资源的官方定义核对后再写入。
- 按 IP 地址、条目 ID 等筛选条件缩小查询范围的输入属性未在离线摘要中覆盖：需要按条件筛选时，先查询目标官方 schema（ROS `GetResourceType` 或对应官方文档页）确认属性名、类型与取值约束后再写入；不得凭印象、API/SDK 参数或创建资源字段推断列表数据源的筛选属性，不得臆造筛选参数或取值；默认返回范围以官方文档为准。

返回值（`Fn::GetAtt` 可取属性）共 2 项，均为列表类字段，与创建资源 `ALIYUN::DirectMail::Ipfilter` 的 3 项返回值（`CreateTime`、`IpAddress`、`IpfilterId`）、域名类资源的[共用返回值](#共用返回值) 18 项列表及 `DATASOURCE::DirectMail::Domains` 的 2 项输出均不同，不得混用：

- `IpfilterIds`：查询到的 IP 过滤条目 ID 列表，常用于模板输出。逐字拼写为复数 `IpfilterIds`（不是创建资源返回值使用的单数 `IpfilterId`，也不是 `IpFilterIds` 等变体）；它是列表，不是单个 ID。
- `Ipfilters`：查询到的 IP 过滤条目信息列表。列表项内部字段与嵌套结构离线摘要未展开；需要取用列表项内字段时先查询目标官方 schema 确认完整属性路径，不得凭字段名、API 返回结构或 API/SDK 参数推断 ROS 层级，也不得假定其字段与创建资源的 3 项返回值逐项相同。

与创建资源的对应关系：`IpfilterIds` 中的每个 ID 与 `ALIYUN::DirectMail::Ipfilter` 的返回值 `IpfilterId` 为同一 IP 过滤条目标识，可相互对应，形成“列表查询 → 选定 ID → 条目核对”的链路。这是字段层面的核对方法，用于模板输出核对，不代表已验证任何云端查询结果。

完整示例（以账号下已有 IP 白名单过滤条目为前提，查询条目列表并输出条目 ID 列表）：仅声明 `DATASOURCE::DirectMail::Ipfilters` 一个资源，仅使用 `RefreshOptions` 属性与 `PrimaryResult` 一个输出。资源逻辑 ID `Primary`、参数名 `PrimaryRefreshOptions`、输出名 `PrimaryResult` 为本场景用户指定的名称，生成时逐字使用，不得改名、加后缀或用其他示例名称替代。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryRefreshOptions": {
      "Type": "String"
    }
  },
  "Resources": {
    "Primary": {
      "Type": "DATASOURCE::DirectMail::Ipfilters",
      "Properties": {
        "RefreshOptions": { "Ref": "PrimaryRefreshOptions" }
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Value": { "Fn::GetAtt": ["Primary", "IpfilterIds"] }
    }
  }
}
```

示例说明与适用条件：

- `PrimaryRefreshOptions` 为 String 参数，不设置 `Default`，取值必须由调用方在部署时提供，且须落在 `RefreshOptions` 的合法值 `Always`、`Never` 内；本例按用户要求仅声明 String 类型，不主动添加未要求的参数元数据。
- `Resources.Primary` 显式给出 `Properties`，`Resources.Primary.Properties.RefreshOptions` 通过 `{"Ref": "PrimaryRefreshOptions"}` 引用该已声明参数。
- 输出 `PrimaryResult` 使用 `{"Fn::GetAtt": ["Primary", "IpfilterIds"]}` 取条目 ID 列表；`Primary` 是已声明资源，`IpfilterIds` 在上述 2 项返回值列表内。
- 适用场景：账号下已存在 IP 白名单过滤条目，按调用方提供的刷新策略查询条目列表并输出条目 ID 列表，供与创建资源结果对应核对或后续引用。模板不添加其他资源、属性或输出；该限制来自本场景的用户要求，不是产品全局约束。本例名称仅在本场景逐字使用，其他任务按用户指定命名。
- 易错差异：本页 `DATASOURCE::DirectMail::Domains` 示例复用了 `Primary`、`PrimaryRefreshOptions`、`PrimaryResult` 等名称，但两者是查询不同对象的数据源；本例 `Type` 必须逐字为 `DATASOURCE::DirectMail::Ipfilters`，不得因名称相同而写成 `DATASOURCE::DirectMail::Domains`，也不得对后者取 `IpfilterIds`。
- 本例未写入筛选条件属性；需要筛选时先按上文规则查询官方 schema 确认字段，再按用户要求补充，不臆造参数值。
- 需要按开关参数条件化执行查询并同步控制输出时，沿用[条件资源与输出（通用模式）](#条件资源与输出通用模式)的最小完整骨架：`<资源类型>` 取 `DATASOURCE::DirectMail::Ipfilters`，`<输出属性名>` 只能取 `IpfilterIds` 或 `Ipfilters`；条件化时 `Properties` 仍须显式给出，仅按用户要求写入已确认属性（如 `RefreshOptions`），条件必填项依据官方资源定义核对。是否条件化按用户要求选择，本例的无条件写法不是该资源的唯一合法形态。
- 免去通用骨架占位符选型替换的该数据源专用最小条件化完整骨架（占位符命名、非任何具体场景的答案）见[IP 白名单条目列表数据源的最小条件化骨架](#ip-白名单条目列表数据源的最小条件化骨架)：`Properties` 仅含已确认的可选 `RefreshOptions`，不保留通用骨架中的必填占位属性，输出属性限自身 2 项返回值。

来源：https://help.aliyun.com/zh/ros/developer-reference/datasource-directmail-ipfilters#concept-8fe85d8

## 共用返回值

按官方摘要，两类资源的可用输出属性（`Fn::GetAtt` 可取属性）一致，共 18 项（保留原文拼写 `TracefRecord`）：

`CnameAuthStatus`、`CnameConfirmStatus`、`CnameRecord`、`CreateTime`、`DefaultDomain`、`DnsMx`、`DnsSpf`、`DnsTxt`、`DomainId`、`DomainName`、`DomainType`、`IcpStatus`、`MxAuthStatus`、`MxRecord`、`SpfAuthStatus`、`SpfRecord`、`TlDomainName`、`TracefRecord`。

- `DomainId` 为域名 ID，常用于模板输出，或作为 `DATASOURCE::DirectMail::Domain` 的必填输入，形成资源到数据源的引用链；`DomainName` 也常用于输出；DNS 校验记录类属性（如 `CnameRecord`、`MxRecord`、`SpfRecord`）可按需输出。
- `Fn::GetAtt` 的属性名必须逐项落在上述列表内；各字段具体含义与未列出属性的取值以官方文档/schema 为准，使用前确认。
- 上述共用返回值列表仅适用于 `ALIYUN::DirectMail::Domain` 与 `DATASOURCE::DirectMail::Domain` 两类资源；`ALIYUN::DirectMail::Ipfilter` 的 `Fn::GetAtt` 属性名按其自身输出列表（`CreateTime`、`IpAddress`、`IpfilterId`）逐项核对，见对应资源小节。
- `DATASOURCE::DirectMail::Domains`（列表数据源）不适用上述 18 项共用返回值列表；其 `Fn::GetAtt` 属性名限于自身输出列表（`DomainIds`、`Domains`）。`DomainIds` 的列表元素可对应 `DATASOURCE::DirectMail::Domain` 的单查输入 `DomainId`，单查返回字段再按上述列表核对，见对应资源小节。
- `DATASOURCE::DirectMail::Ipfilters`（IP 白名单条目列表数据源）同样不适用上述 18 项共用返回值列表；其 `Fn::GetAtt` 属性名限于自身输出列表（`IpfilterIds`、`Ipfilters`）。`IpfilterIds` 的列表元素可对应 `ALIYUN::DirectMail::Ipfilter` 的返回值 `IpfilterId`，见对应资源小节。

## 引用与命名规则（通用）

- 用户明确指定的资源逻辑 ID 必须逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID；不得自行改名、添加后缀或用示例名称替代。本页占位符不是可用命名。
- `Ref` 的合法目标：已声明的资源、已声明的参数，或支持的 ROS 伪参数。
- `Fn::GetAtt` 的合法目标：仅已声明资源的合法属性（形如 `["<资源逻辑ID>", "<属性名>"]`）；不能把参数或伪参数作为被取属性的资源。
- 两个运算符的合法目标集合不同，须分别核对，不得混用或合并为同一组目标。

## 模板编写通用规则

- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；可选能力（如 `RefreshOptions`）可以介绍，但须说明启用条件，仅在用户要求或场景明确需要时启用并按合法值填写。
- 用户以文字明确指定的资源模式、版本或规格，应显式写入对应 ROS 属性，即使取值等于服务默认值。
- 用户要求参数由调用方提供时，参数不设置 `Default`。
- `AssociationProperty` 与 `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内（完整路径如 `Parameters.<参数名>.AssociationProperty`），仅按用户指定的字段和值填写。
- 修改既有模板时，保留用户指定命名及所有未授权改动的部分；本页资源约束仅适用于涉及的资源类型，不据此删除既有非目标资源。
- 若用户限定仅使用指定资源与输出，模板不得额外添加其他资源或输出；该限制来自用户要求，不是产品全局约束。
- 任务必需但本页未覆盖或无法确认的字段，应查询目标官方 schema（ROS `GetResourceType` 或对应官方文档页）；仍无法确认时在交付说明中明示，不臆造参数值。

## 条件资源与输出（通用模式）

- 需要按开关参数决定是否创建/查询时，常见做法是字符串参数加 `AllowedValues`，在 `Conditions` 中用 `Fn::Equals` 比较开关参数的 `Ref` 与指定值，例如 `{"Fn::Equals": [{"Ref": "<开关参数名>"}, "<环境值>"]}`。
- `Condition` 字段可分别设置在资源条目（`Resources.<逻辑ID>.Condition`）和输出条目（`Outputs.<输出名>.Condition`）上，取值必须是已声明的条件名；受条件控制的资源，其相关输出应带相同 `Condition`，避免条件不成立时输出引用不存在的资源。
- 条件名、参数名、逻辑 ID 均按用户指定逐字使用。
- 用户给出的是命名规则而非逐字名称时（例如固定前缀加环境名首字母大写形式），对开关参数 `AllowedValues` 中的每个环境值按同一规则逐一生成条件名，保持前缀、大小写与拼写一致；生成后资源与输出的 `Condition` 必须与 `Conditions` 中声明的名称逐字一致，不得另行改名、加后缀，也不得只声明被引用的那一个条件。
- 用户指定 `Fn::Equals` 操作数顺序（如第一个操作数引用开关参数、第二个为环境值）时，逐字按该顺序书写；`AllowedValues` 的取值及顺序也按用户指定保留。

最小条件控制与输出引用局部片段（占位符命名，非完整模板；实际生成时必须逐字替换为用户指定的名称，`<资源类型>` 按选型填写）：

```json
{
  "Conditions": {
    "<条件名>": { "Fn::Equals": [{ "Ref": "<开关参数名>" }, "<环境值>"] }
  },
  "Resources": {
    "<资源逻辑ID>": {
      "Type": "<资源类型>",
      "Condition": "<条件名>",
      "Properties": { "<必填属性名>": { "Ref": "<参数名>" } }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Condition": "<条件名>",
      "Value": { "Fn::GetAtt": ["<资源逻辑ID>", "<输出属性名>"] }
    }
  }
}
```

- `<开关参数名>` 与 `<参数名>` 须先在 `Parameters` 中声明（开关参数建议 String 类型并配 `AllowedValues`）；`<环境值>` 按用户指定值逐字填写。条件不成立时受控资源不创建，输出因带同一 `Condition` 一并跳过，避免引用不存在的资源。
- `<输出属性名>` 必须落在 `<资源类型>` 对应资源的可用输出列表内（`ALIYUN::DirectMail::Ipfilter` 用其自身 3 项返回值，域名类资源用共用返回值列表）。
- 同一核对规则适用于列表数据源：选 `DATASOURCE::DirectMail::Domains` 时，`<输出属性名>` 只能取 `DomainIds` 或 `Domains`，不得套用域名类共用返回值列表；`<必填属性名>` 占位符按该资源已确认的属性替换（离线摘要仅确认可选 `RefreshOptions`，未确认必填输入），不得为凑必填项臆造字段。
- 选 `DATASOURCE::DirectMail::Ipfilters` 时同理，`<输出属性名>` 只能取 `IpfilterIds` 或 `Ipfilters`，不得套用创建资源 `ALIYUN::DirectMail::Ipfilter` 的 3 项返回值、域名类共用返回值列表或 `DATASOURCE::DirectMail::Domains` 的输出；`<必填属性名>` 占位符按该资源已确认的属性替换（离线摘要仅确认可选 `RefreshOptions`，未确认必填输入），不得为凑必填项臆造字段。
- 列表数据源的最小条件化输入形态：`DATASOURCE::DirectMail::Ipfilters` 与 `DATASOURCE::DirectMail::Domains` 的离线摘要均未确认必填输入，套用上述骨架时，`<必填属性名>` 占位属性与为其配套的业务参数 `<参数名>` 不适用，应一并省去，不得为凑结构臆造属性或参数。用户未要求写入任何属性时，`Properties` 键仍须显式给出，可写为空对象 `{}`（该数据源已知属性均为可选）；用户要求控制刷新策略时，`Properties` 仅写 `RefreshOptions`，取字面量 `Always`/`Never`，或经 `Ref` 引用已声明的 String 参数（不设 `Default`、由调用方提供，实参取值同样限这两个值）。条件不成立时受控数据源不创建、不执行查询，带同一 `Condition` 的输出（如取 `IpfilterIds` 或 `DomainIds` 的输出）一并跳过；开关参数与条件名仍按用户指定逐字命名，`<输出属性名>` 仍限所选数据源自身 2 项返回值。
- 用户要求为每个环境值声明条件时，即使没有资源或输出引用，也逐项写入 `Conditions`，并核对用户指定的函数与操作数顺序。

配套的最小 `Parameters` 声明片段（占位符命名，与上面的条件片段合并进同一个 JSON 对象，并补上顶层 `"ROSTemplateFormatVersion": "2015-09-01"`，即构成含 `Parameters`、`Conditions`、`Resources`、`Outputs` 的最小完整条件模板骨架；不是第二个独立模板）：

```json
{
  "Parameters": {
    "<开关参数名>": {
      "Type": "String",
      "AllowedValues": ["<环境值>", "<其他环境值>"]
    },
    "<参数名>": { "Type": "String" }
  }
}
```

输入核对（合并后逐项检查）：

- `<环境值>` 在条件片段与本片段中必须逐字一致，且应包含在开关参数的 `AllowedValues` 内（若设置）；否则合法入参永远无法使该条件成立。`AllowedValues` 的具体取值与顺序按用户指定保留，未指定时不自行虚构枚举。
- 用户要求参数由调用方提供时，`<开关参数名>` 与 `<参数名>` 均不设置 `Default`；`Fn::Equals` 按字符串比较，开关参数保持 String 类型。
- 应用到本产品时按选型替换占位符：如选 `ALIYUN::DirectMail::Ipfilter`，则 `<必填属性名>` 为 `IpAddress`、`<输出属性名>` 为 `IpfilterId`；如选 `ALIYUN::DirectMail::Domain`，则 `<必填属性名>` 为 `DomainName`、`<输出属性名>` 从共用返回列表中选取。实际逻辑 ID、参数名、输出名仍逐字使用用户指定值。

合并后的最小完整条件模板骨架如下（与上面两个片段逐项一致，免去手工拼接；占位符命名，仅示意结构，不是任何具体场景的答案，也不是第二个 `ALIYUN::DirectMail::Ipfilter` 完整示例。适用于用户要求按开关参数选择环境、条件化创建资源并同步控制输出的场景；实际生成时全部占位符逐字替换为用户指定的名称与取值，`<资源类型>` 按选型填写）：

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "<开关参数名>": {
      "Type": "String",
      "AllowedValues": ["<环境值>", "<其他环境值>"]
    },
    "<参数名>": { "Type": "String" }
  },
  "Conditions": {
    "<条件名>": { "Fn::Equals": [{ "Ref": "<开关参数名>" }, "<环境值>"] }
  },
  "Resources": {
    "<资源逻辑ID>": {
      "Type": "<资源类型>",
      "Condition": "<条件名>",
      "Properties": { "<必填属性名>": { "Ref": "<参数名>" } }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Condition": "<条件名>",
      "Value": { "Fn::GetAtt": ["<资源逻辑ID>", "<输出属性名>"] }
    }
  }
}
```

- 本骨架仅含一个开关参数、一个业务输入参数、一个条件、一个受控资源与一个受控输出，是满足条件控制与输出引用的最小结构；`AllowedValues` 仅在该环境选择场景下示意取值约束，实际取值与顺序按用户指定保留。按用户要求扩展条件项（如为 `<其他环境值>` 追加未被引用的条件）或资源时，沿用同一结构与上述输入核对规则，不添加未要求的可选属性。

按用户要求为每个环境值逐项声明条件时的最小 `Conditions` 扩展片段（占位符命名，仅替换上面合并骨架中的 `Conditions` 对象，其余部分逐项不变；不是任何具体场景的答案，也不构成新的完整模板示例）：

```json
{
  "Conditions": {
    "<条件名>": { "Fn::Equals": [{ "Ref": "<开关参数名>" }, "<环境值>"] },
    "<其他条件名>": { "Fn::Equals": [{ "Ref": "<开关参数名>" }, "<其他环境值>"] }
  }
}
```

- 适用条件：仅当用户要求为每个环境值声明条件时逐项写入；每个条件对应开关参数 `AllowedValues` 中的一个环境值，条件名按用户指定逐字命名。是否逐项声明按用户要求选择，不是产品全局约束。
- `<其他条件名>` 即使未被任何资源或输出引用，也必须按用户要求声明；未被引用的条件是合法声明。资源与输出的 `Condition` 仍各取用户指定的一个已声明条件名（如 `<条件名>`），不得因声明了多个条件而擅自改挂或叠加条件。
- 输入核对：`<环境值>`、`<其他环境值>` 须与开关参数 `AllowedValues` 中的取值及顺序逐字一致、互不相同，且两个条件的 `Fn::Equals` 均为第一个操作数 `{"Ref": "<开关参数名>"}`、第二个为对应环境值；操作数顺序按用户指定保留。环境值重复会使两个条件同时成立，环境值不在 `AllowedValues` 内会使对应条件永远不成立。

### IP 白名单条目列表数据源的最小条件化骨架

针对 `DATASOURCE::DirectMail::Ipfilters` 的最小条件控制与输出引用完整骨架，把上文通用骨架按该数据源已确认的输入形态实例化：离线摘要未确认必填输入，`Properties` 仅写已确认的可选 `RefreshOptions`（经 `Ref` 引用调用方提供的 String 参数），不保留通用骨架中的 `<必填属性名>` 占位属性及其配套业务参数。占位符命名，仅示意结构，不是任何具体场景的答案，也不替代上文该资源的无条件完整示例；实际生成时全部占位符逐字替换为用户指定的名称与取值，不得套用其他示例的名称。适用于用户要求按开关参数条件化查询 IP 白名单条目列表并同步控制输出的场景。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "<开关参数名>": {
      "Type": "String",
      "AllowedValues": ["<环境值>", "<其他环境值>"]
    },
    "<刷新策略参数名>": { "Type": "String" }
  },
  "Conditions": {
    "<条件名>": { "Fn::Equals": [{ "Ref": "<开关参数名>" }, "<环境值>"] }
  },
  "Resources": {
    "<资源逻辑ID>": {
      "Type": "DATASOURCE::DirectMail::Ipfilters",
      "Condition": "<条件名>",
      "Properties": {
        "RefreshOptions": { "Ref": "<刷新策略参数名>" }
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Condition": "<条件名>",
      "Value": { "Fn::GetAtt": ["<资源逻辑ID>", "IpfilterIds"] }
    }
  }
}
```

输入核对（逐项检查）：

- 开关参数保持 String 类型，`AllowedValues` 的取值与顺序按用户指定保留，未指定枚举时不自行虚构；`Fn::Equals` 第一操作数引用开关参数、第二为环境值，顺序按用户指定书写；`<环境值>` 在条件与 `AllowedValues` 中逐字一致，否则合法入参永远无法使条件成立。
- `<刷新策略参数名>` 为 String 参数、不设 `Default`、由调用方提供，实参取值限 `RefreshOptions` 的合法值 `Always`、`Never`；用户未要求控制刷新策略时，省去该参数并把 `Properties` 写为空对象 `{}`（`Properties` 键仍须显式给出），不得为凑结构臆造属性或参数。
- 资源条目与输出条目带同一 `Condition`；条件不成立时数据源不创建、不执行查询，输出同步跳过，避免引用不存在的资源。用户要求为每个环境值声明条件时，为 `<其他环境值>` 追加对应条件（即使未被资源或输出引用），并逐项核对函数与操作数顺序。
- 输出 `Value` 的 `Fn::GetAtt` 目标是已声明资源 `<资源逻辑ID>`，属性名只能取 `IpfilterIds` 或 `Ipfilters`（本骨架示意 `IpfilterIds`），不得套用创建资源 `ALIYUN::DirectMail::Ipfilter` 的 3 项返回值、域名类共用返回值列表或 `DATASOURCE::DirectMail::Domains` 的输出。
- 本骨架仅含一个开关参数、一个刷新策略参数、一个条件、一个受控数据源与一个受控输出，是该数据源满足条件控制与输出引用的最小结构；是否条件化、是否写入 `RefreshOptions` 均按用户要求选择，不添加未要求的可选属性。同一结构适用于 `DATASOURCE::DirectMail::Domains`，但 `Type` 与输出属性须按其自身输出列表（`DomainIds`、`Domains`）替换，不得跨资源沿用。

字段约束来源：https://help.aliyun.com/zh/ros/developer-reference/datasource-directmail-ipfilters#concept-8fe85d8（`RefreshOptions` 取值与输出列表）；条件与函数写法为 ROS 模板通用结构，见上文[条件资源与输出（通用模式）](#条件资源与输出通用模式)。


## 离线校验清单与易错点

校验清单：

- 模板可解析为 JSON，资源类型拼写正确。
- 每个资源显式给出 `Properties`，必填属性齐全：`ALIYUN::DirectMail::Domain` 的 `DomainName`、`DATASOURCE::DirectMail::Domain` 的 `DomainId`。
- `ALIYUN::DirectMail::Ipfilter` 显式给出 `Properties` 且必填 `IpAddress` 齐全；其 `Fn::GetAtt` 属性名限于自身 3 项返回值（`CreateTime`、`IpAddress`、`IpfilterId`），不适用域名类共用返回值列表。
- `DATASOURCE::DirectMail::Domains` 显式给出 `Properties`；离线摘要确认的输入仅可选 `RefreshOptions`（未确认必填输入），仅在用户要求或场景需要时写入，取值（含经 `Ref` 传入的实参）限 `Always`、`Never`；其 `Fn::GetAtt` 属性名限于自身 2 项返回值（`DomainIds`、`Domains`），不适用域名类共用返回值列表。
- `DATASOURCE::DirectMail::Ipfilters` 显式给出 `Properties`；离线摘要确认的输入仅可选 `RefreshOptions`（未确认必填输入），仅在用户要求或场景需要时写入，取值（含经 `Ref` 传入的实参）限 `Always`、`Never`；其 `Fn::GetAtt` 属性名限于自身 2 项返回值（`IpfilterIds`、`Ipfilters`），不适用域名类共用返回值列表，也不适用创建资源 `ALIYUN::DirectMail::Ipfilter` 的 3 项返回值或 `DATASOURCE::DirectMail::Domains` 的输出。
- `Ref` / `Fn::GetAtt` 的目标均已声明，且符合上文各自的合法目标规则；`Fn::GetAtt` 的属性名在对应资源的共用返回值列表内。
- 输出属性名按“资源自身的可用输出列表”逐资源核对，上一条所说的列表即指该资源对应的那一份：`ALIYUN::DirectMail::Domain` 与 `DATASOURCE::DirectMail::Domain` 用[共用返回值](#共用返回值) 18 项；`ALIYUN::DirectMail::Ipfilter` 用 `CreateTime`、`IpAddress`、`IpfilterId` 3 项；`DATASOURCE::DirectMail::Domains` 用 `DomainIds`、`Domains` 2 项。跨资源套用列表即为错误。
- 上一条的逐资源输出列表补充：`DATASOURCE::DirectMail::Ipfilters` 用 `IpfilterIds`、`Ipfilters` 2 项，同样不得跨资源套用列表；资源类型与输出列表必须配套，类型写成其他数据源时不得沿用本资源的输出属性。
- `Condition` 引用的条件已在 `Conditions` 中声明，条件资源与相关输出的条件一致。
- 用户要求为每个环境值声明条件时，`Conditions` 逐项齐全（含未被引用的条件），`Fn::Equals` 的函数与操作数顺序与用户指定一致。
- 用户以命名规则（而非逐字名称）指定条件名时，逐个环境值核对生成的条件名（前缀、大小写、拼写）与 `Conditions` 声明及资源、输出的 `Condition` 引用逐字一致。
- 用户指定的逻辑 ID、参数名、输出名与引用表达式逐字一致；文字指定的模式、版本或规格已落实到对应 ROS 属性（即使等于服务默认值也显式写入）。逐项复核表达式时，用户约束优先于本页示例写法。
- 模板输出字段可对照共用返回值列表逐项核实。

易错点：

- 把数据源当作创建域名使用；`DomainId` 指向尚未创建的域名；误用 `DomainName` 作为数据源查询输入。
- 对参数或伪参数使用 `Fn::GetAtt`。
- 擅自更改用户指定的逻辑 ID，或把 `Ref` 与 `Fn::GetAtt` 的合法目标混为一谈。
- 把 `IpfilterId` 误写为 `IpFilterId` 等变体；把域名类共用返回值列表套用到 `ALIYUN::DirectMail::Ipfilter`（如误取 `DomainId`），或对其使用 3 项返回值之外的属性；漏写用户要求的未被引用条件。
- 把 `DATASOURCE::DirectMail::Domains` 列表数据源当作单查数据源误传 `DomainId`；把输出 `DomainIds` 误写为单数 `DomainId` 等变体；把域名类共用返回值列表套用到该列表数据源，或对其使用 `DomainIds`、`Domains` 之外的属性；未经官方 schema 确认就臆造筛选属性、取值或 `Domains` 列表项的嵌套字段。
- 把 `DATASOURCE::DirectMail::Ipfilters` 的类型误写为 `DATASOURCE::DirectMail::Domains` 或 `ALIYUN::DirectMail::Ipfilter`（示例名称相同不代表类型可互换），或把该列表数据源当作创建资源误传 `IpAddress`；把输出 `IpfilterIds` 误写为单数 `IpfilterId` 或 `IpFilterIds` 等变体；对 `DATASOURCE::DirectMail::Domains` 取 `IpfilterIds`，或对该列表数据源使用 `IpfilterIds`、`Ipfilters` 之外的属性（含创建资源 3 项返回值或域名类共用返回值列表）；未经官方 schema 确认就臆造筛选属性、取值或 `Ipfilters` 列表项的嵌套字段。

以上仅为模板生成与离线校验结论，不宣称库存、权限、部署或运行时健康已验证。

## 查询顺序与临时故障处理

1. 先查本页与随任务提供的离线官方产品摘要。
2. 字段未覆盖、取值范围不明或存在版本差异时，查询 ROS `GetResourceType` 资源 schema 或官方文档对应资源页。
3. API 元数据或文档搜索出现临时故障（如元数据暂不可用，错误信息 `temporarily unavailable`、域名解析失败）时，短暂等待后对同一调用重试一次；仍失败则如实报告临时故障并继续离线校验，不得据此判定该 API 不受支持，并在交付说明中注明未能在线核实的范围。

## 官方来源

- `ALIYUN::DirectMail::Domain`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-directmail-domain#concept-f465378
- `DATASOURCE::DirectMail::Domain`：https://help.aliyun.com/zh/ros/developer-reference/datasource-directmail-domain
- `DATASOURCE::DirectMail::Domains`：https://help.aliyun.com/zh/ros/developer-reference/datasource-directmail-domains#concept-4e7cbf1
- `ALIYUN::DirectMail::Ipfilter`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-directmail-ipfilter#concept-c95b6af
- `DATASOURCE::DirectMail::Ipfilters`：https://help.aliyun.com/zh/ros/developer-reference/datasource-directmail-ipfilters#concept-8fe85d8

本页属性与输出列表依据上述官方页面的离线摘要核对；URL 记录出处，本页不要求联网抓取。
