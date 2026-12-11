# CDN 的 ROS 资源与数据源

本页适用于在阿里云 ROS 原生模板中创建与查询 CDN 加速域名，覆盖资源 `ALIYUN::CDN::Domain` 与数据源 `DATASOURCE::CDN::Domain` 的必填属性、可查询属性、返回值与相互依赖关系。字段名、类型、枚举与约束依据离线官方摘要（ROS 资源目录与 GetResourceType 属性摘要）及官方 ROS 资源文档核实（来源见文末）；标注“摘要截断/未覆盖”的内容使用前须查询目标官方 schema。其他 CDN 资源类型不在本页范围内，使用前应查询官方资源目录。本页结论仅适用于模板生成与离线校验，不代表库存、权限、云端部署或运行时健康已验证。

相关导航：[CDN 选型与接入](knowledge://clouds/aliyun/products/cdn/cdn.md)、[回源与私有 OSS](knowledge://clouds/aliyun/products/cdn/origins.md)、[ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)、[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)、[产品导航](knowledge://clouds/aliyun/products/index.md)。

本页的最小示例说明资源字段与局部依赖，不等于已选业务方案的完整实现。输出格式、参数表单要求和模板校验入口遵循当前执行流程的 Skill，产品字段说明不替代这些流程规则。

## 资源与依赖关系

| 类型 | 用途 | 必填 Properties | Fn::GetAtt 返回属性 |
| --- | --- | --- | --- |
| `ALIYUN::CDN::Domain` | 创建并管理加速域名 | `CdnType`、`DomainName` | `Arn`、`Cname`、`DomainName` |
| `DATASOURCE::CDN::Domain` | 按 `DomainName` 查询已有加速域名信息，只读，不创建域名 | `DomainName` | `CdnType`、`CertificateConfig`、`Cname`、`DomainName`、`ResourceGroupId`、`Scope`、`Sources`、`Tags` |

- 数据源被查询的域名必须已存在：可以是栈外已有域名，或同一模板中由 `ALIYUN::CDN::Domain` 创建的域名；域名不存在时查询无法成立。
- 同模板依赖：数据源的 `Properties.DomainName` 通过 `Fn::GetAtt` 引用已声明域名资源的 `DomainName` 返回属性，形成隐式依赖，使查询在域名创建之后执行，无需额外 `DependsOn`；数据源直接查询模板外域名时无模板内依赖。
- 离线摘要未给出 `ALIYUN::CDN::Domain` 的 `Ref` 返回值；跨资源传递域名时使用已核实的 `Fn::GetAtt` 取 `DomainName`，如需 `Ref` 语义请查官方文档确认。
- 两者返回属性集合不同：`Arn` 仅资源提供；`CdnType`、`CertificateConfig`、`ResourceGroupId`、`Scope`、`Sources`、`Tags` 仅数据源提供；`Cname`、`DomainName` 两者均可取。取属性前先核对对象类型，不得跨类型混用。

## ALIYUN::CDN::Domain 属性与约束

以下属性均位于该资源的 `Properties` 下。

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `CdnType` | string | 必填 | 加速域名业务类型。枚举：`web`（图片与小文件）、`download`（大文件）、`video`（音视频点播）、`liveStream`。取值必须属于该枚举；`liveStream` 的业务说明在离线摘要中被截断，以官方文档为准。 |
| `DomainName` | string | 必填 | CDN 加速域名。支持以 `.` 开头的泛域名，官方示例格式如 `.a.com`。 |
| `CheckUrl` | string | 可选 | 健康检查 URL。 |
| `OriginServers` | list | 可选 | 回源地址列表，与 `Sources` 功能相同但优先级更高；最多 20 项（Length.Max=20）。摘要未提供列表项内部字段，使用前查询官方 schema。 |
| `ResourceGroupId` | string | 可选 | 资源组 ID；留空时系统自动填入默认资源组 ID。仅在用户要求时写入。 |
| `Scope` | string | 可选 | 加速区域。已核实取值：`domestic`（默认，仅中国内地）、`overseas`（全球，不含中国内地）。其余取值在摘要中被截断（仅见以 `g` 开头的值），完整枚举使用前以官方文档或 GetResourceType 核实。 |
| `Sources` | string | 可选 | 回源地址列表（摘要标注类型为 string，勿与 `OriginServers` 的 list 混淆）。与 `OriginServers` 同时配置时后者优先。内部格式摘要未展开，使用前核实官方 schema，不得凭 API/SDK 参数推断嵌套。 |
| `Tags` | list | 可选 | 标签，创建时最多 20 个（Length.Max=20）。列表项含 `Key`、`Value` 两个属性，`Key` 必填；完整路径 `Properties.Tags[].Key`、`Properties.Tags[].Value`。 |
| `TopLevelDomain` | string | 可选 | 顶级域名，仅白名单用户可配置，普通模板不要主动填写。 |

`Fn::GetAtt` 返回属性：`Arn`、`Cname`、`DomainName`。注意不包含 `ResourceGroupId`。

## DATASOURCE::CDN::Domain 属性与输出

以下属性均位于该数据源的 `Properties` 下。

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `DomainName` | string | 必填 | 要查询的加速域名。 |
| `RefreshOptions` | string | 可选 | 栈更新时数据源资源的刷新策略。枚举：`Always`、`Never`；`Never` 表示栈更新时从不刷新数据源资源。`Always` 的完整语义与默认值在摘要中被截断，使用前查官方 schema 确认。 |

`Fn::GetAtt` 返回属性：`CdnType`、`CertificateConfig`、`Cname`、`DomainName`、`ResourceGroupId`、`Scope`、`Sources`、`Tags`。返回属性中 `CertificateConfig`、`Sources`、`Tags` 等的嵌套结构摘要未覆盖，需要时查询 GetResourceType。

## 引用与命名通用规则

- 用户明确指定的资源逻辑 ID 必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。本页示例中的逻辑 ID、参数名、输出名均为占位符。
- `Ref` 可以引用已声明资源、已声明参数或支持的 ROS 伪参数（如 `ALIYUN::StackId`）。
- `Fn::GetAtt` 只能获取已声明资源的合法返回属性，第一个元素必须是已声明资源的逻辑 ID；参数与伪参数不能作为被取属性的资源。两条规则的合法目标集合分别适用，不得合并为同一组目标。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性；已选方案依赖的回源、鉴权、应用接入也属于业务必需，不能因其 Schema 属性可选而省略。不主动补齐无关的可选默认值（如未要求不写 `Scope`、`ResourceGroupId`、`Tags`）；用户明确指定的取值即使等于服务默认值，也要显式写入对应属性。可介绍常用可选能力并说明启用条件。
- 用户明确要求的参数、条件、输出等结构必须逐项落实并保留；即使某条件未被任何资源或输出引用，也不得自行删除或改名。
- 必填属性值未由用户给定时，优先通过 `Ref` 接入调用方提供的参数，不写入未经核实的固定取值；参数由调用方提供时不写 `Default`。
- `AssociationProperty` / `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数定义内；用户已指定的字段和值须逐项保留，未指定时遵循当前执行流程的参数规范，关联类型使用已核实的值，不凭空编造。参数规范见[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- 条件控制：资源与 `Outputs` 均可设置 `Condition`，按参数取值启停资源与输出；`Fn::Equals` 常以 `{"Ref": "<参数名>"}` 为第一操作数、与对应允许取值比较。条件不满足时资源不创建，挂同一条件的输出也不生效。
- 产品资源类型约束只适用于本次涉及的资源，不得据此删除既有非目标资源；用户指定的命名及未授权改动的部分必须保留。
- 任务必需但未确认的字段应查询目标官方 schema，无法确认则明确说明，不编造取值；不得凭字段名或 API/SDK 参数推断 ROS 层级。

## 典型场景：创建域名并查询输出

在同一模板中创建加速域名，再由数据源引用查询，并通过 Outputs 输出可核对的域名属性。最短局部示例（占位符，非完整模板；仅含必填属性，可选属性按用户要求或条件必填补充）：

```json
{
  "Resources": {
    "<域名逻辑ID>": {
      "Type": "ALIYUN::CDN::Domain",
      "Properties": {
        "CdnType": { "Ref": "<CdnType参数名>" },
        "DomainName": { "Ref": "<域名参数名>" }
      }
    },
    "<数据源逻辑ID>": {
      "Type": "DATASOURCE::CDN::Domain",
      "Properties": {
        "DomainName": { "Fn::GetAtt": ["<域名逻辑ID>", "DomainName"] }
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Value": { "Fn::GetAtt": ["<数据源逻辑ID>", "Cname"] }
    }
  }
}
```

- 数据源通过 `Fn::GetAtt` 取域名资源的 `DomainName`，建立隐式依赖；两个必填属性由调用方参数经 `Ref` 提供。
- Outputs 可按需改为资源侧 `Arn`、`Cname`、`DomainName`，或数据源侧 `CdnType`、`Scope`、`ResourceGroupId` 等已核实返回属性；属性必须属于对应对象的返回属性列表。需要 `Arn` 时直接对域名资源做 `Fn::GetAtt`；需要 `ResourceGroupId` 时从数据源获取。
- 该结构可通过 ROS 模板校验核对资源引用与输出定义的正确性；实际模板须将占位符逐字替换为用户指定的名称。

## 易错差异

- `ResourceGroupId` 是 `ALIYUN::CDN::Domain` 的可选输入属性，但不在其 `Fn::GetAtt` 返回值中；需要输出 `ResourceGroupId` 时应从 `DATASOURCE::CDN::Domain` 获取，不要对域名资源直接取该属性。
- 向 `ALIYUN::CDN::Domain` 取 `CdnType`、`Scope`、`Sources`、`Tags`、`CertificateConfig`、`ResourceGroupId`，或向 `DATASOURCE::CDN::Domain` 取 `Arn`，均不在对应返回属性列表内；需要这些属性时应从正确对象获取。
- `OriginServers` 与 `Sources` 功能相同但前者优先级更高；摘要类型分别为 list 与 string，不得互相套用结构。
- `CdnType` 必须取枚举值，按业务类型选择，不能填写枚举外的字符串。
- `Scope` 的服务端默认值为 `domestic`；用户需求或已选方案要求其他加速区域时必须显式配置，否则不为补齐默认值而主动写入。
- 泛域名必须以 `.` 开头；`TopLevelDomain` 仅白名单用户可配置。
- `Tags` 最多 20 个且每项 `Key` 必填；`OriginServers` 最多 20 项。
- `RefreshOptions` 是数据源属性，只影响栈更新时的刷新行为，不是域名资源的属性。

## 查询顺序与必要校验

查询顺序：

1. 优先使用本页已核实字段。
2. 完整 schema 与嵌套结构：ROS `GetResourceType`。执行环境用 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<类型>"})`；仅有 API 元数据工具的环境用 `aliyun_api_doc` 查询 ROS `GetResourceType`。
3. 文档补充：`aliyun_doc_search`（ROS 传 `category_id=28850`）或官方 URL。
4. 临时错误处理：`GetResourceType` 返回“元数据暂时不可用”或文档检索出现 DNS 解析失败（Temporary failure in name resolution）属临时错误。短暂等待后原样重试同一调用一次；仍失败则回退本页与其他渠道，如实说明哪些字段未核实，不得反复重试、不得据此判定 API 或产品不受支持，也不得填入未经核实的取值。

交付前至少完成：

- 模板语法有效；本页示例为 JSON，执行流程要求 YAML 时按对应语法生成。`ROSTemplateFormatVersion` 为 `"2015-09-01"`。
- 资源类型拼写正确：`ALIYUN::CDN::Domain`、`DATASOURCE::CDN::Domain`。
- 必填属性齐全：资源 `CdnType`、`DomainName`；数据源 `DomainName`。
- 写入的 `CdnType`、`Scope`、`RefreshOptions` 取值属于已核实枚举。
- `Ref` 目标均为已声明资源、已声明参数或支持的伪参数；`Fn::GetAtt` 目标均为已声明资源，且属性在其返回属性列表内。
- 用户指定的逻辑 ID、参数名、输出名逐字保留；Outputs 的 `Value` 引用可解析；逐项复核用户明确指定的参数元数据、条件与引用表达式，即使本页示例使用另一种有效写法，也按用户约束输出。
- 写入后回读核对；当前执行流程提供 `ros_validate_template` 时使用该入口，不用标准 PyYAML 替代 ROS 短标签校验。没有专门入口时，可用 `aliyun_api(product="ros", action="ValidateTemplate", params={"TemplateURL": <模板文件路径>})` 校验（TemplateURL 支持工作目录内本地文件路径）；模板错误就地修复后重试，环境错误按当前流程处理。
- 本页与离线校验仅证明模板生成与结构正确；数据源实际查询结果依赖部署后的云端状态，不宣称库存、权限、部署或运行时健康已验证。

## 官方来源与未覆盖字段

- `ALIYUN::CDN::Domain`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-cdn-domain#concept-y23-vk3-fhb
- `DATASOURCE::CDN::Domain`：https://help.aliyun.com/zh/ros/developer-reference/datasource-cdn-domain
- 本页字段依据离线提供的 ROS 资源目录与 GetResourceType 属性摘要整理；URL 仅记录出处，不需联网抓取。以下信息在摘要中被截断或未覆盖，使用前应查询上述官方文档或 GetResourceType 实时 schema：`Scope` 的完整枚举、`CdnType` 中 `liveStream` 的业务说明、`OriginServers` 列表项内部结构、`Sources` 的内部格式、数据源返回属性 `CertificateConfig` 等的嵌套结构、`RefreshOptions` 的 `Always` 完整语义与默认值、`ALIYUN::CDN::Domain` 的 `Ref` 返回值。
