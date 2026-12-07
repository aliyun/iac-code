# 数据管理 DMS

本页适用于阿里云 ROS 原生模板，覆盖 `ALIYUN::DMS::Instance`（将数据库实例注册到 DMS）与 `DATASOURCE::DMS::Database`（查询已注册数据库的信息）。字段、类型、枚举、范围与输出均以文末官方来源为准；官方离线摘要中被截断的枚举与条件说明已逐处标注，生成模板前应按「查询顺序与重试」核对目标官方 schema。本页资源约束仅适用于上述两个资源，不据此增删模板中的其他既有资源。本页只支撑模板生成与离线语法校验，不代表已验证云端库存、权限、部署或运行时健康。通用参数写法见 [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)，模板最佳实践（条件部署、常用函数、Outputs 等）见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 能力导航

- 注册数据库实例到 DMS：见「ALIYUN::DMS::Instance」。
- 查询已注册数据库的元数据：见「DATASOURCE::DMS::Database」。
- 先注册后查询的组合场景与依赖顺序：见「资源关系与典型场景」。
- 命名保留、引用规则、属性取舍：见「通用模板规则」；常见混淆见「易错差异」；交付校验见「必要校验」；schema 查询与瞬时故障处置见「查询顺序与重试」。

## 查询顺序与重试

1. 先读本页与随附离线官方产品知识；具体字段疑问再查目标类型的官方 schema：`aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<类型>"})`；官方文档用 `aliyun_doc_search`（ROS 传 category_id=28850）。
2. GetResourceType 元数据临时不可用或文档搜索出现 DNS 解析失败等瞬时网络错误时：短暂等待后对同一调用原样重试一次；仍失败则如实报告临时故障，退回已核实的离线知识继续并标注未核实项，不得判定该 API 不支持或文档不存在，不得臆造字段。
3. 任务必需但尚未确认的字段（含本页标注截断的枚举与条件触发值）：查询目标官方 schema；仍无法确认时在交付说明中写明未确认，不写入未经核实的参数值、产品范围或部署结论。

## 资源关系与典型场景

- `ALIYUN::DMS::Instance`：把一个数据库实例注册进 DMS 管理（建立注册关系，不创建数据库本身）；创建成功后实例才在 DMS 中完成注册。
- `DATASOURCE::DMS::Database`：只读数据源，按 `Host` + `Port` + `SchemaName` 查询已注册到 DMS 的单个数据库信息，不创建或注册任何资源，没有 `InstanceId` 输入；目标未注册或数据库实际不存在时查询失败。
- 依赖方向：数据源查询的前提是实例已成功注册到 DMS。同一模板内先注册后查询时，数据源必须依赖实例资源，保证创建顺序：
  - 推荐用属性引用建立隐式依赖：数据源的 `Host`、`Port` 通过 `Fn::GetAtt` 取自实例资源的输出属性，ROS 会先创建实例再解析数据源。
  - 若数据源属性全部来自参数、与实例资源无引用关系，应显式为数据源资源添加 `DependsOn` 指向实例资源。
- 数据源也可单独查询存量已注册实例，模板内不强制包含注册资源；跨栈场景须先确认数据库已注册到 DMS 再使用数据源查询。是否同模板注册取决于用户需求，不是产品全局限制。

最短局部结构示例（逻辑 ID 与参数名均为占位符，实际生成时必须逐字替换为用户指定的名称；示例仅示意依赖结构，未列全必填属性）：

```json
{
  "Resources": {
    "<实例逻辑ID>": {
      "Type": "ALIYUN::DMS::Instance",
      "Properties": {
        "Host": { "Ref": "<Host参数名>" },
        "Port": { "Ref": "<Port参数名>" }
      }
    },
    "<数据源逻辑ID>": {
      "Type": "DATASOURCE::DMS::Database",
      "Properties": {
        "Host": { "Fn::GetAtt": ["<实例逻辑ID>", "Host"] },
        "Port": { "Fn::GetAtt": ["<实例逻辑ID>", "Port"] },
        "SchemaName": { "Ref": "<SchemaName参数名>" }
      }
    }
  }
}
```

示例仅示意依赖结构：实例资源还须显式声明下表全部必填属性；取注册实例 ID 用 `{"Fn::GetAtt": ["<实例逻辑ID>", "InstanceId"]}`，取查询数据库的 SID 用 `{"Fn::GetAtt": ["<数据源逻辑ID>", "Sid"]}`。完整模板须含 `ROSTemplateFormatVersion`、`Parameters`、`Resources`、`Outputs` 等顶层段，并通过 ROS 模板语法校验。

## ALIYUN::DMS::Instance（注册数据库实例）

用途：将数据库实例注册到 DMS，使其纳入 DMS 管理。以下属性均位于 `Resources.<逻辑ID>.Properties` 下，为平铺字段，无嵌套配置对象。

必填属性（13 个，全部须显式声明）：

| 属性 | 类型 | 说明与约束 |
|---|---|---|
| DatabasePassword | string | 数据库登录密码；敏感信息，经参数传入并设 `NoEcho: true` |
| DatabaseUser | string | 数据库登录用户名 |
| DbaUid | integer | 实例 DBA 的阿里云账号 UID，可在 DMS 企业版控制台查询；与租户 ID `Tid` 含义不同，也不是数据库登录账号 |
| EnvType | string | 环境类型；官方摘要确认 `product`（生产）、`dev`（测试）等取值，完整枚举被截断，生成前核对官方文档或 GetResourceType |
| ExportTimeout | integer | 导出超时时间，单位：秒 |
| Host | string | 数据库连接地址（endpoint） |
| InstanceAlias | string | 实例别名，便于快速检索实例 |
| InstanceSource | string | 实例来源；官方摘要确认 `PUBLIC_OWN`（公网自建数据库）、`RDS`（云数据库 RDS），条件说明涉及 `ECS_OWN`；完整枚举被截断，以官方文档为准 |
| InstanceType | string | 数据库引擎类型；取值 `MySQL`、`SQLServer`、`PostgreSQL`、`Oracle`、`DRDS`、`OceanBase`、`Mongo`、`Redis` |
| NetworkType | string | 网络类型；AllowedValues：`CLASSIC`、`VPC` |
| Port | integer | 数据库连接端口；官方摘要未给范围约束，需要时查官方 schema |
| QueryTimeout | integer | 查询超时时间，单位：秒 |
| SafeRule | string | 企业安全规则名称，按企业实际安全规则填写；官方摘要中「查询指定安全规则」的方式说明被截断，需要时核对官方文档或 GetResourceType |

可选与条件必填属性（仅在用户要求或条件触发时填写，不主动补默认值）：

| 属性 | 类型 | 说明与启用条件 |
|---|---|---|
| EcsInstanceId | string | 数据库所在 ECS 实例 ID；`InstanceSource` 为 `ECS_OWN`（ECS 自建）时条件必填* |
| EcsRegion | string | 数据库所在地域；`InstanceSource` 为 `ECS_OWN` 或 VPC 类来源时条件必填* |
| VpcId | string | 所属 VPC 的 ID；`InstanceSource` 为 VPC 类来源时条件必填* |
| Sid | string | 数据库 SID；`InstanceType` 为 `PostgreSQL` 或 `Oracle` 时条件必填* |
| Tid | integer | 租户 ID，可在 DMS 企业版控制台「系统管理 > 实例管理」查询 |
| UseDsql | integer | 是否开启跨库查询；AllowedValues：`0`（关闭）、`1`（开启），非布尔值 |
| DataLinkName | string | 跨库查询的数据链路名称 |
| DdlOnline | integer | 是否开启在线 DDL 服务；官方摘要注明仅部分数据库类型支持（适用范围被截断），启用前核对官方文档 |

\* 官方摘要在条件触发取值处截断（"ECS_OWN or VP…"、"set to VPC…"、"PostgreSQL or Ora…"），`EcsInstanceId` 的触发说明亦被截断。`ECS_OWN` 在摘要中逐字出现予以保留；VPC 类触发值未完整确认，不得猜测或补写未经核实的来源枚举。生成模板前如需完整触发枚举，以官方文档或 ROS GetResourceType 返回核实。

输出属性（`Fn::GetAtt` 合法目标）：`Host`、`InstanceId`、`Port`。`InstanceId` 为注册生成的 DMS 实例 ID；`Host`、`Port` 可用于向 `DATASOURCE::DMS::Database` 传递连接信息并建立隐式依赖。`Sid`、`InstanceAlias` 等是该资源的输入属性而非输出，不能对其使用 `Fn::GetAtt` 获取。

## DATASOURCE::DMS::Database（查询已注册数据库）

用途：查询已在 DMS 注册的数据库的元数据；只读，不创建或修改资源。查询目标必须已完成注册，依赖顺序见「资源关系与典型场景」。以下属性均位于 `Resources.<逻辑ID>.Properties` 下。

必填属性：

| 属性 | 类型 | 说明与约束 |
|---|---|---|
| Host | string | 数据库连接地址 |
| Port | integer | 数据库连接端口；Range：Min 1，Max 65535 |
| SchemaName | string | 数据库 schema 名称 |

可选属性：

| 属性 | 类型 | 说明与约束 |
|---|---|---|
| RefreshOptions | string | 栈更新时数据源刷新策略；AllowedValues：`Always`、`Never`；`Never` 表示更新时不刷新该数据源（完整语义见官方文档） |
| Sid | string | 数据库 SID |
| Tid | integer | 租户 ID |

输出属性（`Fn::GetAtt` 合法目标）：`CatalogName`、`DatabaseId`、`DbType`、`DbaId`、`DbaName`、`Encoding`、`EnvType`、`Host`、`InstanceAlias`、`InstanceId`、`OwnerIdList`、`OwnerNameList`、`Port`、`SchemaName`、`SearchName`、`Sid`、`State`。

说明：该数据源没有 `InstanceId` 输入，按 `Host` + `Port` + `SchemaName` 定位数据库；`Sid` 在此既是可选输入也是输出，数据库 SID 应从该数据源的输出获取。

## 易错差异

- `InstanceType` 是数据库引擎类型（`MySQL` 等），`InstanceSource` 是实例来源（`RDS`、`PUBLIC_OWN` 等），两个维度不得混填。
- `EnvType` 取值为小写环境标识（`product`、`dev` 等）；`NetworkType` 为大写枚举（`CLASSIC`、`VPC`），注意大小写差异。
- `DbaUid`（DBA 的阿里云账号 UID）与 `Tid`（DMS 租户 ID）均为 integer 但含义不同，不可互换；两者都不是数据库登录凭据，登录凭据是 `DatabaseUser` / `DatabasePassword`。
- `Sid` 在两个资源中角色不同：对 `ALIYUN::DMS::Instance` 是条件必填输入（`PostgreSQL`/`Oracle` 等），不是输出；对 `DATASOURCE::DMS::Database` 既是可选输入也是输出。实例输出仅 `Host`/`InstanceId`/`Port`，不能 `Fn::GetAtt` 其 `Sid`、`InstanceAlias` 等输入属性。
- `Port`、`ExportTimeout`、`QueryTimeout`、`DbaUid`、`Tid`、`UseDsql`、`DdlOnline` 为整型属性，对应参数用 Number 类型，不要写成字符串；`UseDsql` 取 `0`/`1`，不是布尔值。
- 约束按资源分别核对：数据源 `Port` 有明确 Range 1–65535；实例 `Port` 的官方摘要未给范围约束，不得把数据源的范围迁移过去，不得凭同名字段或 API/SDK 参数推断 ROS 层级与约束。
- 条件必填遗漏：`InstanceType` 为 `PostgreSQL`/`Oracle` 时遗漏 `Sid`，或特定 `InstanceSource` 下遗漏 `EcsInstanceId`/`EcsRegion`/`VpcId`，即不满足官方条件必填约束。
- `DATASOURCE::DMS::Database` 只做查询，注册实例必须用 `ALIYUN::DMS::Instance`；查询未注册的数据库不会返回目标数据，同模板组合使用时必须保证注册先于查询（属性引用或 `DependsOn`）。

## 通用模板规则

- 命名逐字保留：用户明确指定的资源逻辑 ID、参数名、条件名（`Conditions` 键）、输出名必须原样使用；`Ref` / `Fn::GetAtt` 必须引用这些 ID，不得自行改名、添加后缀或用示例名称替代。本文示例占位符仅示意结构。
- 引用规则（两个运算符的合法目标集合不同，不得混用）：
  - `Ref` 可以引用已声明的资源、已声明的参数或支持的 ROS 伪参数。
  - `Fn::GetAtt` 只能获取已声明资源的合法输出属性（见各资源「输出属性」清单），第一个元素必须是已声明资源的逻辑 ID；参数和伪参数不能作为被取属性的对象，属性名必须在该资源的输出清单内。
- 属性填写范围：生成或修改业务模板时，每个资源显式写出 `Properties`，仅补充用户要求、必填或条件必填的属性，不主动补齐可选属性的默认值；用户明确指定的模式、规格或取值即使等于服务默认值，也显式写入对应属性。可选能力（如 `UseDsql`、`DdlOnline`）仅在用户需要且满足启用条件时添加。
- 参数定义：参数 `Type` 与属性类型对应（string → String，integer → Number）；敏感参数（如 `DatabasePassword`）设 `NoEcho: true`；`AssociationProperty`、`AssociationPropertyMetadata` 位于 `Parameters.<参数名>` 的定义内，仅按用户明确指定的字段和值填写，不臆造未确认的关联属性取值。用户明确指定的 `AllowedValues` 取值与顺序须逐项依序保留；用户要求参数由调用方提供时，不自行添加 `Default`；其余参数元数据仅按用户明确指定写入。通用参数规范（Label、分组等）见 [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。
- 条件资源与条件输出：在 `Conditions` 中用 `Fn::Equals` 定义条件（操作数可为 `{"Ref": "<参数名>"}` 与常量），资源与输出通过各自的 `Condition` 字段引用同一条件。按用户要求定义全部条件；条件可以仅被部分资源或输出引用，未被引用的条件不创建资源，也不影响模板语法合法性。通用用法见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- 层级不得推断：字段层级以 ROS schema 为准，不得凭字段名或 API/SDK 参数推断 `Properties`、配置对象与列表项的嵌套关系。
- 未确认字段：任务必需但本页未覆盖或标注截断的字段与枚举，先查官方文档或 ROS GetResourceType；无法确认时如实说明，不写入臆造值。
- 资源范围：本页资源类型约束仅适用于所列两个资源，不据此增删模板中既有的其他非目标资源。

## 必要校验

交付模板前执行离线校验：

1. 回读模板文件，确认可解析为 JSON，含 `ROSTemplateFormatVersion`，`Parameters`/`Resources`/`Outputs` 等顶层段按需求齐全、符合 ROS 模板语法。
2. 逐项核对用户指定的逻辑 ID、参数名、条件名、`Ref` / `Fn::GetAtt` 表达式、参数元数据（如 `NoEcho`、`AllowedValues` 取值与顺序、`Default` 是否按要求添加）与条件挂载；确认每个资源显式声明 `Properties`，必填属性无遗漏，条件必填按 `InstanceSource` / `InstanceType` 取值逐项核对。即使本页示例使用另一种有效写法，也按用户约束输出。
3. 枚举与范围合法（`NetworkType`、`UseDsql`、`RefreshOptions`、数据源 `Port` 范围等）。
4. `Ref` / `Fn::GetAtt` 目标合法：`Ref` 引用已声明资源、参数或支持的伪参数；`Fn::GetAtt` 属性在对应资源输出清单内；用户指定的逻辑 ID 与参数名逐字一致。
5. 在线可用时通过 `aliyun_api(product="ros", action="ValidateTemplate", params={"TemplateURL": <模板文件路径>})` 做模板语法校验；不可用时完成上述离线校验，并说明在线校验未执行。

本页知识仅支撑模板生成与离线语法校验，不代表已验证云端库存、账号权限、实际部署或运行时健康，不得据此宣称已验证。

## 官方来源

- ALIYUN::DMS::Instance：https://help.aliyun.com/zh/ros/developer-reference/aliyun-dms-instance#concept-1930538
- DATASOURCE::DMS::Database：https://help.aliyun.com/zh/ros/developer-reference/datasource-dms-database
- 字段与约束摘录自随附离线官方产品知识（ROS 资源目录与 GetResourceType 属性摘要）；截断处已在正文标注，使用前查询目标官方 schema 核实。
- ROS 模板参数规范：knowledge://clouds/aliyun/products/ros/template-parameters.md
- ROS 模板最佳实践：knowledge://clouds/aliyun/products/ros/ros-template.md