# 云原生数据仓库 AnalyticDB PostgreSQL 版（GPDB）ROS 资源参考

本页路径：`knowledge://clouds/aliyun/products/gpdb/gpdb.md`。

导航：适用范围 · 资源关系与创建顺序 · ALIYUN::GPDB::Account（账号） · ALIYUN::GPDB::Database（数据库） · 典型场景与模板片段 · 模板编写通用规则 · 必要校验（离线） · 字段核对与重试指引 · 官方来源
资源组导航：ALIYUN::GPDB::DBResourceGroup（资源组）——必填属性、输出、适用条件与完整最小模板示例见下文同名章节。

## 适用范围

- 本文覆盖 ROS 资源类型 `ALIYUN::GPDB::Account`（账号）与 `ALIYUN::GPDB::Database`（数据库），用于在**已有** AnalyticDB PostgreSQL 实例上通过 ROS 模板初始化访问账号和数据库；适用于本产品原生 ROS JSON 模板（`ROSTemplateFormatVersion` 为 `"2015-09-01"`）的生成与离线校验。
- 两类资源都不创建实例：`DBInstanceId` 必须指向已存在的实例，实例 ID 由调用方参数或模板中其他已声明资源的返回值提供。
- 本文约束仅适用于上述两类资源，不构成对其他 GPDB 资源类型的约束；不得据本文删除既有非目标资源。涉及其他资源类型时查询对应官方 schema。
- 本页另覆盖 `ALIYUN::GPDB::DBResourceGroup`（资源组），用于在**已有**实例上创建资源组，字段、适用条件与完整示例见「ALIYUN::GPDB::DBResourceGroup（资源组）」章节；上文“两类资源”仅指 Account 与 Database。各类型的约束只适用于其自身，不在类型之间互相推广，也不据此删除既有非目标资源。
- 本文仅支撑模板生成与离线校验，不宣称云端库存、权限、部署结果或运行时健康已验证。
- 字段约束、枚举与返回值以文末官方来源为准。本文未覆盖或无法确认的字段，应在生成模板前查询目标官方 schema（ROS `GetResourceType` 元数据或官方资源文档页），无法确认时在交付中说明，不得虚构。

## 资源关系与创建顺序

- 依赖实例：两类资源均必填 `Properties.DBInstanceId`（string）；在同一实例上初始化账号和数据库时，两者应引用同一实例 ID。实例详情可调用 `DescribeDBInstances` 查询（Account 官方文档注明）。
- 资源组同样依赖实例：`ALIYUN::GPDB::DBResourceGroup` 必填 `Properties.DBInstanceId`（string），指向已存在的实例；与账号/数据库在同一实例上配置时引用同一实例 ID。在官方摘要覆盖的属性范围内，资源组与 Account/Database 之间没有属性引用关系，不形成隐式依赖，仅共同依赖同一实例；需要控制先后顺序时用 `DependsOn` 显式声明。
- 账号先于数据库（条件性规则）：`ALIYUN::GPDB::Database` 的 `Owner` 必填，取值为数据库属主账号名。
  - 当 `Owner` 使用同模板中 `ALIYUN::GPDB::Account` 新建的账号时，`Owner` 写为对该账号资源 `AccountName` 输出的 `Fn::GetAtt` 引用，由引用表达式形成隐式依赖，ROS 先创建账号再创建数据库；不要仅依赖资源在模板中的声明顺序。
  - 若两资源属性之间没有引用关系但仍需控制先后顺序，用 `DependsOn` 显式声明数据库依赖账号。
  - 当 `Owner` 使用参数传入的已有账号名时，数据库与同模板中新建账号资源之间无直接依赖，仅共同依赖实例，无强制先后顺序。
- 层级说明：下文两类资源的各属性均直接位于各自 `Properties` 下，无嵌套配置对象或列表项；不得凭字段名或 API/SDK 参数名推断 ROS 层级。
- `Owner` 的细化取值约束（如是否限定账号类型）与 `DatabaseName` 的命名规则官方摘要未覆盖，任务需要时查询官方 schema 或官方文档页确认，未确认的细节不得写成事实。
- 层级补充：`ALIYUN::GPDB::DBResourceGroup` 的 `DBInstanceId`、`ResourceGroupName` 直接位于 `Properties` 下；`Properties.ResourceGroupConfig` 是 map（JSON 配置对象），其内部字段位于 `Properties.ResourceGroupConfig.<字段>`，不在 `Properties` 顶层，也不是列表项。内部字段名与取值以官方 schema 为准，不得凭字段名或 API/SDK 参数名推断 ROS 层级。

## ALIYUN::GPDB::Account（账号）

用途：在已有实例上创建数据库账号。默认创建高权限账号（`AccountType` 默认 `Super`）；需要普通账号时显式设置 `AccountType` 为 `Normal`。

Properties（均为 string）：

| 属性 | 必填 | 约束与说明 |
| --- | --- | --- |
| `AccountName` | 是 | 账号名。仅小写字母、数字、下划线（`_`）；以小写字母开头，以小写字母或数字结尾；长度 2–16；不能为 `root`，不能以 `gp` 开头。 |
| `AccountPassword` | 是 | 密码。长度 8–32；至少包含大写字母、小写字母、数字、特殊字符四类中的三类；特殊字符仅限 `!@#$%^&*()_+=-`。 |
| `DBInstanceId` | 是 | 已有实例的 ID，可通过 `DescribeDBInstances` 查询。 |
| `AccountDescription` | 否 | 账号描述，仅需描述时写入。 |
| `AccountType` | 否 | 枚举 `Super` / `Normal`；默认 `Super`（高权限账号），`Normal` 创建普通账号；仅在需要普通账号时显式设置。 |

官方 AllowedPattern（逐字）：

- `AccountName`：`^(?!root$)(?!gp)[a-z][a-z0-9_]{0,14}[a-z0-9]$`
- `AccountPassword`：`^(?=.*[a-zA-Z])(?=.*[a-z0-9])(?=.*[a-z!@#$%^&*()_+=-])(?=.*[A-Z0-9])(?=.*[A-Z!@#$%^&*()_+=-])(?=.*[0-9!@#$%^&*()_+=-])[a-zA-Z0-9!@#$%^&*()_+=-]{8,32}$|^$`。模式另含允许空字符串的 `|^$` 分支，但该属性必填，取值仍须由调用方显式提供。

可引用的返回值（`Fn::GetAtt`）：`AccountName`、`DBInstanceId`。

易错点：

- `AccountPassword`、`AccountType`、`AccountDescription` 属于 Properties 但不在输出列表中，不能作为 `Fn::GetAtt` 目标。
- `AccountName` 为 `root`、以 `gp` 开头、长度或字符不合规都会被 AllowedPattern 拒绝；`AccountType` 仅允许 `Super` / `Normal`。

## ALIYUN::GPDB::Database（数据库）

用途：在已有实例上创建数据库并指定属主。

Properties（均为 string）：

| 属性 | 必填 | 约束与说明 |
| --- | --- | --- |
| `DBInstanceId` | 是 | 已有实例的 ID。 |
| `DatabaseName` | 是 | 数据库名。 |
| `Owner` | 是 | 数据库属主账号名；使用同模板内账号时引用其 `AccountName` 输出，依赖与顺序见「资源关系与创建顺序」。 |
| `CharacterSetName` | 否 | 字符集，默认 `UTF8`；仅当需要其他字符集时显式写入。 |
| `Collate` | 否 | 区域设置参数，指定字符串比较/排序规则。 |
| `Ctype` | 否 | 区域设置参数，指定字符分类/大小写转换规则。 |
| `Description` | 否 | 数据库描述。 |

可引用的返回值（`Fn::GetAtt`）：`AccessPrivilege`、`CharacterSetName`、`Collate`、`ConnLimit`、`Ctype`、`DBInstanceId`、`DatabaseName`、`Description`、`Owner`、`Size`、`TableSpace`。

易错点：

- 输出列表与 Properties 不是同一集合：`AccessPrivilege`、`ConnLimit`、`Size`、`TableSpace` 只出现在输出中；两者共有的属性（如 `DBInstanceId`、`DatabaseName`、`Owner`）同样可用 `Fn::GetAtt` 引用。可引用性以输出列表为准，不要按属性名推断。
- 缺少必填 `Owner`，或 `Owner` 指向尚未创建的账号，会导致创建失败。

## ALIYUN::GPDB::DBResourceGroup（资源组）

用途：在**已有** AnalyticDB PostgreSQL 实例上创建资源组。本资源不创建实例：`DBInstanceId` 必须指向已存在的实例，实例 ID 由调用方参数或同模板中其他已声明资源的返回值提供，可调用 `DescribeDBInstances` 查询（官方文档注明）。

适用条件（仅适用于本类型）：

- 实例已存在是本资源创建的前提；本节仅支撑模板生成与离线校验，不承诺资源组在云端的实际生效结果，也不宣称库存、权限、部署或运行时健康已验证。
- 官方摘要注明“其他部署模式的条件必选项请依据对应资源定义核对”：不同部署模式下可能存在额外条件必填项；实例版本、存储模式等适用范围限制官方摘要未覆盖。任务涉及时先查目标官方 schema（ROS `GetResourceType` 元数据或官方资源文档页），无法确认时在交付中说明，不得写入未核实的参数值或云端结果承诺。
- 逻辑 ID、引用与最小属性集遵循「模板编写通用规则」：用户指定的逻辑 ID 逐字保留，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值。

Properties（依据官方 `GetResourceType` 摘要，三者均必填，完整路径为 `Resources.<逻辑ID>.Properties.<属性>`）：

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `DBInstanceId` | string | 是 | 已有实例的 ID，可通过 `DescribeDBInstances` 查询。 |
| `ResourceGroupConfig` | map（JSON 对象） | 是 | 资源组配置，是 `Properties` 下的配置对象，不是列表项或字符串；ROS 资源文档列出 `CpuRateLimit`、`MemoryLimit`、`MemorySharedQuota`、`MemorySpillRatio` 和 `Concurrency` 五个数值字段，完整路径为 `Properties.ResourceGroupConfig.<字段>`。 |
| `ResourceGroupName` | string | 是 | 资源组名称。官方摘要未给出命名 AllowedPattern 或长度约束；有命名疑问时查询官方文档确认，不得套用 `ALIYUN::GPDB::Account` 的账号名规则。 |

可引用的返回值（`Fn::GetAtt`）：`ResourceGroupConfig`、`ResourceGroupName`。

易错点：

- 输出列表与 Account/Database 不同：本资源输出**不含** `DBInstanceId`；它是必填输入，但不能作为该资源的 `Fn::GetAtt` 目标。可引用性以本资源输出列表为准，不要按其他 GPDB 资源的输出列表类推。
- `ResourceGroupConfig` 是 map（JSON 对象）而非字符串：经 `Type` 为 `Json` 的参数整体 `Ref` 传入，参数取值由调用方提供。输入示例为 `{"CpuRateLimit":10,"MemoryLimit":12,"MemorySharedQuota":20,"MemorySpillRatio":75,"Concurrency":3}`。
- 官方摘要未列出本资源的可选属性；不要为“补齐字段”而写入未核实的属性名或取值。

### 完整最小模板示例（在既有实例上创建资源组）

场景与输入：实例已存在；实例 ID、资源组配置、资源组名全部由调用方提供，三个参数均不设默认值。本示例的逻辑 ID `Primary`、参数名 `PrimaryDBInstanceId`（String）、`PrimaryResourceGroupConfig`（Json，`NoEcho: true` 位于该参数定义内）、`PrimaryResourceGroupName`（String）与输出名 `PrimaryResult` 是本示例的固定写法，生成此示例时逐字使用；业务模板中用户明确指定的命名按「模板编写通用规则」逐字保留，本示例命名不构成产品限制。示例仅含指定资源、属性与输出，未声明条件开关；如需按开关选择创建，按「模板编写通用规则」的条件创建用法由用户指定条件名与取值。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryDBInstanceId": {
      "Type": "String"
    },
    "PrimaryResourceGroupConfig": {
      "Type": "Json",
      "NoEcho": true
    },
    "PrimaryResourceGroupName": {
      "Type": "String"
    }
  },
  "Resources": {
    "Primary": {
      "Type": "ALIYUN::GPDB::DBResourceGroup",
      "Properties": {
        "DBInstanceId": {"Ref": "PrimaryDBInstanceId"},
        "ResourceGroupConfig": {"Ref": "PrimaryResourceGroupConfig"},
        "ResourceGroupName": {"Ref": "PrimaryResourceGroupName"}
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Value": {"Fn::GetAtt": ["Primary", "ResourceGroupName"]}
    }
  }
}
```

可验证的输出检查点（离线）：

- 模板为合法 JSON，`ROSTemplateFormatVersion` 为 `"2015-09-01"`；仅含 1 个资源 `Primary`（`ALIYUN::GPDB::DBResourceGroup`），显式给出 `Properties`，且仅含 `DBInstanceId`、`ResourceGroupConfig`、`ResourceGroupName` 三个属性，分别 `Ref` 对应已声明参数。
- 参数恰为 `PrimaryDBInstanceId`（String）、`PrimaryResourceGroupConfig`（Json）、`PrimaryResourceGroupName`（String）三个，均无 `Default`；`NoEcho: true` 位于 `Parameters.PrimaryResourceGroupConfig` 定义内。
- 输出恰为 `PrimaryResult`，`Outputs.PrimaryResult.Value` 逐字为 `{"Fn::GetAtt": ["Primary", "ResourceGroupName"]}`：第一元素是已声明资源 `Primary`，第二元素 `ResourceGroupName` 在其官方输出列表内。
- 部署后（如实际执行）：`PrimaryResult` 的值应等于调用方传入的 `PrimaryResourceGroupName`；资源组是否创建成功、配置是否实际生效以 ROS 堆栈事件与实例侧查询为准，本页不预先承诺云端结果。

官方来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-gpdb-dbresourcegroup

## 典型场景与模板片段

场景：在已有 AnalyticDB PostgreSQL 实例上，通过 ROS 模板创建数据库并初始化访问账号。前提：实例已存在；实例 ID、账号名、密码、数据库名由调用方提供。两资源通过同一 `DBInstanceId` 关联实例，`Owner` 引用账号的 `AccountName` 输出保证先账号后数据库。

最短局部示例（所有 `<...>` 均为占位符，不是完整模板；用户指定名称时必须逐字替换并同步全部引用）：

```json
{
  "Resources": {
    "<账号逻辑ID>": {
      "Type": "ALIYUN::GPDB::Account",
      "Properties": {
        "AccountName": {"Ref": "<账号名参数>"},
        "AccountPassword": {"Ref": "<账号密码参数>"},
        "DBInstanceId": {"Ref": "<实例ID参数>"}
      }
    },
    "<数据库逻辑ID>": {
      "Type": "ALIYUN::GPDB::Database",
      "Properties": {
        "DBInstanceId": {"Ref": "<实例ID参数>"},
        "DatabaseName": {"Ref": "<数据库名参数>"},
        "Owner": {"Fn::GetAtt": ["<账号逻辑ID>", "AccountName"]}
      }
    }
  },
  "Outputs": {
    "<账号名输出>": {"Value": {"Fn::GetAtt": ["<账号逻辑ID>", "AccountName"]}},
    "<数据库名输出>": {"Value": {"Fn::GetAtt": ["<数据库逻辑ID>", "DatabaseName"]}}
  }
}
```

- 示例仅包含必填属性；可选属性只在用户要求或条件必填时补充。
- 密码建议经 `NoEcho: true` 的 String 参数传入，避免明文回显。
- 输出项可暴露官方支持的返回值，如账号名 `AccountName`、数据库名 `DatabaseName`。

## 模板编写通用规则

- 逻辑 ID 逐字保留：用户明确指定的资源逻辑 ID 必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。该规则优先于本页任何示例写法。
- `Ref` 与 `Fn::GetAtt` 的合法目标不同，不得混用或合并为同一组目标：
  - `Ref`：可以引用已声明的资源、已声明的参数，或支持的 ROS 伪参数。
  - `Fn::GetAtt`：只能获取已声明资源的合法属性（限于各资源「可引用的返回值」列表）；第一个元素必须是已声明资源的逻辑 ID，不能把参数或伪参数作为被取属性的资源。
- 最小属性集：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值（如 `AccountType: Super`、`CharacterSetName: UTF8`）；可选能力可按上文启用条件按需使用。用户明确指定的取值即使等于服务默认值，也应显式写入对应属性。
- 最小模板范围：用户明确限定资源、参数或输出清单时，仅声明指定项，不自行添加额外资源、参数或输出项；参数取值由调用方提供时，不主动为参数设置默认值，除非用户明确要求。
- 用户明确指定的引用表达式、条件、输出项或参数元数据，逐项按用户要求落实并回读核对，即使本页示例使用另一种有效写法。参数元数据 `NoEcho`、`AssociationProperty`、`AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内（完整路径 `Parameters.<参数名>`），只按用户指定的字段和值填写。
- 条件创建（通用 ROS 用法）：需按开关选择创建资源时，在 `Conditions` 中用 `Fn::Equals` 定义条件（第一操作数 `Ref` 选择参数，第二操作数为对应允许值），并给资源及其输出挂同一 `Condition`；条件不成立时对应资源与输出不创建/不输出。条件名、参数名与取值由用户指定。

## 必要校验（离线）

- 模板为合法 JSON，`ROSTemplateFormatVersion` 为 `"2015-09-01"`；资源 `Type` 拼写正确，每个资源显式给出 `Properties`。
- 必填属性齐全：Account 需 `AccountName`、`AccountPassword`、`DBInstanceId`；Database 需 `DBInstanceId`、`DatabaseName`、`Owner`。
- DBResourceGroup 必填属性齐全：`DBInstanceId`、`ResourceGroupConfig`、`ResourceGroupName`；`ResourceGroupConfig` 为 map（JSON 对象），经参数传入时对应参数 `Type` 为 `Json`，不得传 JSON 字符串；对该资源的 `Fn::GetAtt` 目标仅限 `ResourceGroupConfig`、`ResourceGroupName`。
- 每个 `Ref` 目标存在于 `Parameters` / `Resources` 或为支持的伪参数；每个 `Fn::GetAtt` 的资源已声明且属性在其官方输出列表内。
- `AccountName`、`AccountPassword` 满足官方 AllowedPattern；`AccountType` 如提供，取值在 `Super` / `Normal` 内。
- 需要条件控制的资源与输出已正确关联 `Condition`，条件定义与参数取值一致。
- 用户指定的逻辑 ID、参数名、引用表达式、输出项与元数据（如 `NoEcho`）逐字保留，回读核对无遗漏；用户限定模板范围时，确认模板中无额外资源、参数或输出项。

## 字段核对与重试指引

1. 优先使用本页与随任务提供的离线官方知识确定资源类型、必填字段与输出。
2. 字段级疑问、未覆盖约束或版本差异，先查 ROS `GetResourceType` 元数据（如 `aliyun_api_doc`），再检索官方文档（如 `aliyun_doc_search`、help.aliyun.com 资源页）作为补充出处。
3. 元数据或文档搜索出现临时失败（如 temporarily unavailable、DNS 解析失败）时，短暂等待后对同一调用原样重试一次；仍失败则如实报告临时失败，基于已核实的离线知识与用户明确约束继续，不得据此判定 API 不受支持或资源类型不存在，也不要反复重试同一失败查询。
4. 仍无法确认的字段，在交付中说明未确认状态与查询目标（官方 schema/文档页）；不写入未核实的参数取值、部署能力或云端执行结果。

## 官方来源

- `ALIYUN::GPDB::Account`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-gpdb-account#concept-768399e
- `ALIYUN::GPDB::Database`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-gpdb-database
- `ALIYUN::GPDB::DBResourceGroup`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-gpdb-dbresourcegroup
