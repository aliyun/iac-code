# 云原生分布式数据库 PolarDB-X（DRDS）ROS 参考

本页地址：`knowledge://clouds/aliyun/products/polardbx/polardbx.md`。

导航：[适用范围与来源](#适用范围与来源) · [查找顺序与临时失败处理](#查找顺序与临时失败处理) · [资源关系与依赖](#资源关系与依赖) · [创建数据库](#aliyundrdsdrdsdb创建数据库) · [查询数据库](#datasourcedrdsdrdsdb查询数据库) · [典型场景示例](#典型场景示例创建数据库后查询) · [通用模板规则](#通用模板规则) · [必要校验清单](#必要校验清单)

相关 Wiki：[ROS 原生模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md) · [模板参数规范（AssociationProperty 等）](knowledge://clouds/aliyun/products/ros/template-parameters.md) · [产品知识导航](knowledge://clouds/aliyun/products/index.md)。

## 适用范围与来源

- 本页覆盖 PolarDB-X 1.0（DRDS）数据库的两个 ROS 资源：`ALIYUN::DRDS::DrdsDB`（创建数据库）与 `DATASOURCE::DRDS::DrdsDB`（查询已有数据库）。资源形态依据官方 `DbInstType` 字段描述（面向 PolarDB-X 1.0 数据库）。
- 其他版本、其他形态或其他资源类型未在本页核实；涉及时应查询官方 ROS 资源目录与 `GetResourceType`，不得凭本页推断产品范围或部署能力。
- 本页仅支撑模板生成与离线结构校验，不宣称库存、账号权限、部署可行性或运行时健康已验证。
- 字段类型、必填性、枚举、长度约束与输出属性以随任务提供的离线官方 `GetResourceType` 属性摘要为依据；摘要与目标环境 schema 版本不一致时，以实时 `GetResourceType` 结果为准。
- 官方来源（离线提供，URL 仅记录出处，不访问网络）：
  - `ALIYUN::DRDS::DrdsDB`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-drds-drdsdb#concept-1995583
  - `DATASOURCE::DRDS::DrdsDB`：https://help.aliyun.com/zh/ros/developer-reference/datasource-drds-drdsdb

## 查找顺序与临时失败处理

1. 先读本页已核实的字段与约束；字段足够时直接生成模板，不做多余查询，避免重复读取同一内容。
2. 本页未覆盖的属性、返回值或条件组合，用当前步骤提供的 ROS `GetResourceType` 元数据工具核实目标资源 schema：提供 `aliyun_api` 时优先 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})`；部分步骤仅提供 `aliyun_api_doc`（API 元数据工具，调用形如 `aliyun_api_doc(product="ros", action="GetResourceType", detail="summary")`），也可用于查询。不得凭字段名或 API/SDK 参数推断 ROS 层级。
3. 不熟悉的资源类型、属性或需要官方描述时，用 `aliyun_doc_search`（ROS 传 `category_id=28850`）；摘要不够再用 `web_fetch` 获取完整官方文档（URL 见上文）。
4. 工具可用性随步骤变化：离线模板生成/校验步骤可能不提供 `aliyun_api`、`ros_stack`。此时不要尝试调用或重试，直接用本页已核实字段与可用的文档工具生成，并标注未确认项；模板校验改为本地 JSON 解析与结构断言，在交付说明中如实注明未调用 ROS `ValidateTemplate`，不得宣称线上校验通过。
5. 已提供的工具出现元数据临时不可用、文档搜索或网页抓取 DNS 解析失败等临时故障：短暂等待后对同一调用重试一次；仍失败则如实报告临时失败，改用本页已核实字段并明确标注未确认项，不得据此断言资源或 API 不受支持。
6. 无法确认的字段在交付说明中写明“未确认，需查官方 schema”，不得编造取值。

## 资源关系与依赖

- 创建资源在已有 DRDS 实例上创建数据库：`Properties.DrdsInstanceId` 必填，指向已存在的实例，通常 `{"Ref": "<实例 ID 参数>"}`；实例由调用方提供，本资源不创建 DRDS 实例本身。
- 垂直拆分（`Type` 为 `VERTICAL`）场景通过 `Properties.RdsInstance`（RDS 实例列表）与 `Properties.InstDbName`（数据库列表）绑定底层 RDS 库，并配合 `AccountName`、`Password`；官方描述明确 `AccountName` 须为在所有 RDS 上对相应数据库有访问权限的账号。上述字段在官方摘要中均标为可选；水平拆分（`HORIZONTAL`）等其他场景是否需要这些字段及条件必填组合，以官方资源文档为准，未确认前不得自行断言必填性。
- 数据源按库名只读查询已存在的数据库，不创建或修改数据库：`Properties.DrdsDatabaseName` 必填，前置条件是目标数据库已存在且库名已知（创建资源显式设置 `DbName`，或库名由调用方参数提供）。其 `Properties` 仅接受 `DrdsDatabaseName` 与 `RefreshOptions`，官方摘要未列出实例 ID 属性；不得凭 API/SDK 参数推断并添加 `DrdsInstanceId` 等字段。
- 同一模板中“先创建、后查询”时，查询资源应通过 `DependsOn` 显式依赖创建资源（或建立等效引用依赖），保证创建完成后再查询；缺少依赖时查询可能先于创建完成而失败。创建时的 `DbName` 与查询的 `DrdsDatabaseName` 必须一致，可 `Ref` 同一库名参数。
- 查询结果的属性通过 `Fn::GetAtt` 从数据源资源获取，可在 `Outputs` 中引用（见下文输出属性清单）。
- 官方摘要未枚举 `ALIYUN::DRDS::DrdsDB` 的返回值属性；不要对其使用 `Fn::GetAtt` 获取库名或其他属性。确需输出时，先经 `GetResourceType` 或官方文档核实其返回值列表。

## ALIYUN::DRDS::DrdsDB（创建数据库）

下表属性均位于资源 `Properties` 层级：

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `DrdsInstanceId` | string | 是 | DRDS 实例 ID，实例须已存在。 |
| `AccountName` | string | 否 | 垂直拆分场景下，在所有 RDS 上对相应数据库具有访问权限的账号名。 |
| `DbInstType` | string | 否 | 挂载的存储实例类型。ROS 属性允许 `RDS` 或 `POLARDB`，请按实例与拆分场景选择。 |
| `DbInstanceIsCreating` | boolean | 否 | 所需的 ApsaraDB RDS for MySQL 实例是否正在创建中。 |
| `DbName` | string | 否 | 数据库名。schema 中可选；若后续需用数据源查询该库，库名必须已知（创建时指定或由参数约定）。 |
| `Encode` | string | 否 | 数据库编码方式。摘要未给出枚举，取值前核对官方 schema。 |
| `InstDbName` | list | 否 | 垂直拆分时使用，最多指定 5 个 RDS 实例。每项包含必填的 `DbInstanceId`（字符串）和 `ShardDbName`（最多 5 个数据库的列表）。 |
| `Password` | string | 否 | 数据库实例的登录密码；应经 `NoEcho` 参数传入，不硬编码明文。 |
| `RdsInstance` | list | 否 | ROS 属性表将此列为水平拆分时使用的 RDS 实例 ID 列表。资源 schema 约束列表长度为 1–5。 |
| `Type` | string | 否 | 拆分方式。`AllowedValues: ["HORIZONTAL", "VERTICAL"]`（水平拆分 / 垂直拆分）。 |

条件与未确认项：

- `AccountName` 的官方描述明确限定于垂直拆分（`Type=VERTICAL`）场景，摘要将其标记为可选；其余字段随 `Type` 的条件必填关系（水平/垂直拆分各自必须提供哪些字段）摘要未完整枚举，生成前按官方文档或 `GetResourceType` 核实，无法确认时在交付中说明，不要臆测。
- `InstDbName`、`RdsInstance` 是 `Properties` 层级的列表，其列表项字段与嵌套结构摘要未提供；不得凭字段名或 API/SDK 参数推断 ROS 层级或列表项字段，需要时查询官方 schema。
- 创建资源的官方返回属性表为空。查询数据库信息时使用 `DATASOURCE::DRDS::DrdsDB`。

## DATASOURCE::DRDS::DrdsDB（查询数据库）

下表属性均位于资源 `Properties` 层级：

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `DrdsDatabaseName` | string | 是 | 待查询的 DRDS 数据库名，数据库须已存在。 |
| `RefreshOptions` | string | 否 | `Never`（默认）在更新栈时不刷新，`Always` 会重新查询。 |

输出属性（`Fn::GetAtt`，官方摘要枚举，仅限以下六项）：`CreateTime`、`DrdsDatabaseName`、`InstRole`、`Schema`、`SplitMode`、`StorageType`。

摘要未给出各输出属性的类型与含义；不要臆测类型或做未核实的数值运算，需要精确语义时查官方文档。

## 典型场景示例：创建数据库后查询

调用方提供实例 ID 与数据库名。模板在既有实例上创建数据库，然后查询拆分方式。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PolarDbxInstanceId": {
      "Type": "String"
    },
    "DbName": {
      "Type": "String"
    }
  },
  "Resources": {
    "PolarDbxDatabase": {
      "Type": "ALIYUN::DRDS::DrdsDB",
      "Properties": {
        "DrdsInstanceId": {
          "Ref": "PolarDbxInstanceId"
        },
        "DbName": {
          "Ref": "DbName"
        }
      }
    },
    "PolarDbxQuery": {
      "Type": "DATASOURCE::DRDS::DrdsDB",
      "DependsOn": "PolarDbxDatabase",
      "Properties": {
        "DrdsDatabaseName": {
          "Ref": "DbName"
        }
      }
    }
  },
  "Outputs": {
    "SplitMode": {
      "Value": {
        "Fn::GetAtt": [
          "PolarDbxQuery",
          "SplitMode"
        ]
      }
    }
  }
}
```

要点：

- 实例 ID 与库名均由调用方参数提供，不设默认值。`DbName` 虽为可选，但本场景需显式指定，供数据源按同一名称查询（两处 `Ref` 同一参数保持一致），属于场景必需，不是主动补齐可选默认值。
- `DependsOn` 为 ROS 通用资源属性，确保先建库、后查询。
- `Outputs` 仅使用数据源已核实的输出属性，示例用 `SplitMode`，可换用其余五项（`CreateTime`、`DrdsDatabaseName`、`InstRole`、`Schema`、`StorageType`）；创建资源无 `Fn::GetAtt` 输出属性。
- 示例仅含必填字段与场景直接所需字段，未添加任何可选默认值；`Type`、`Password`、`Encode`、`RdsInstance` 等可选字段在实际创建中是否条件必填，以官方 schema 核实后再补充。拆分方式等场景选择不得推广为产品全局限制。

## 通用模板规则

- 逻辑 ID 保留：用户明确指定的资源逻辑 ID、参数名、输出名必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。
- `Ref` 的合法目标：已声明的资源、已声明的参数，或支持的 ROS 伪参数。
- `Fn::GetAtt` 的合法目标：只能获取已声明资源的合法属性，第一个元素必须是资源逻辑 ID，第二个元素必须是该资源已核实返回值列表中的属性；参数和伪参数不能作为被取属性的资源。两个运算符的合法目标集合不同，分别陈述，不得合并或混用。
- 属性补充范围：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；可选能力（如 `RefreshOptions`、`Password`）可介绍并说明启用条件，但默认不写入模板。
- 用户指定取值显式写入：用户明确指定的模式、版本、规格等取值必须显式写入对应 ROS 属性，即使与服务默认值相同；用户指定的命名及未授权改动的部分必须保留。
- 既有模板保护：本页的资源类型约束只适用于涉及的目标资源，不据此删除或改写既有非目标资源。
- 未确认字段：任务必需但本页未覆盖或未确认的字段，查询目标官方 schema（`GetResourceType` / 官方资源文档）；无法确认时在交付说明中注明，不得引入未核实的取值、产品范围或部署能力声明。
- 调用方提供的参数：要求参数由调用方提供时，参数不设默认值。
- 密码安全：数据库密码经 `NoEcho` 参数传入，不在模板或输出中硬编码明文。
- 范围边界：本页仅支撑模板生成与离线校验，不据此宣称库存、权限、部署或运行时健康已验证；个别场景选择不得推广为产品全局限制。

## 必要校验清单

- 必填字段不可互换：创建资源必填 `Properties.DrdsInstanceId`（实例 ID），查询资源必填 `Properties.DrdsDatabaseName`（库名）；不能用实例 ID 充当库名。
- 枚举约束：`Type` ∈ {`HORIZONTAL`, `VERTICAL`}；`DbInstType` ∈ {`RDS`, `POLARDB`}；`RefreshOptions` ∈ {`Always`, `Never`}。
- 列表长度：`InstDbName`、`RdsInstance` 均为 1–5 个元素。
- `Fn::GetAtt` 属性名必须在目标资源已核实的返回值列表内：数据源仅限上文六项；创建型资源的官方输出属性表为空。
- 同栈创建加查询：查询资源 `DependsOn` 创建资源（或等效引用依赖），`DrdsDatabaseName` 与所创建库名一致。
- `Ref` / `Fn::GetAtt` 目标均已声明且合法，与用户指定的逻辑 ID、参数名、输出名及引用表达式逐字一致、无遗漏。
- 模板为合法 JSON，`ROSTemplateFormatVersion` 为 `"2015-09-01"`。
- 摘要未覆盖项（`Encode` 枚举、`InstDbName` / `RdsInstance` 列表项结构、创建资源输出属性、数据源输出属性类型与语义、`RefreshOptions` 中 `Always` 的精确语义、版本差异）：需要时查询官方 `GetResourceType` 与对应资源文档，并在交付说明中标注查询时机与未确认项。
