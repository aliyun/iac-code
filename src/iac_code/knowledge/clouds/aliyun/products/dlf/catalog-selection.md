# DLF 目录资源选型与字段边界

## 何时采用

- **同栈按名称创建**：没有现成目录 ID，且目录由当前栈创建时，采用 `ALIYUN::DataLakeFormation::Catalog`，在 `Properties.Name` 中写入目录名称。创建后用 `Fn::GetAtt` 读取 `CatalogId` 等输出，供同栈下游资源或模板输出使用。官方定义见[ALIYUN::DataLakeFormation::Catalog](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datalakeformation-catalog)。
- **同栈按 Catalog ID 创建**：需求指定该类型，或目录标识已由调用方、外部系统或前置流程给定时，采用 `ALIYUN::DLF::Catalog`，在 `Properties.CatalogId` 中写入取值。需要说明、存储位置或负责人时再评估 `Description`、`LocationUri`、`Owner`。官方定义见[ALIYUN::DLF::Catalog](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dlf-catalog#concept-79a919d)。
- **引用已有目录**：本知识库未核实这两个 ROS 类型支持导入或复用已有目录。若只需使用现有目录，先确认产品 API、控制台或下游资源是否支持显式引用既有目录 ID；不要为了“复用”而重复创建同名 Catalog，也不要把 `CatalogId` 当作导入开关。
- **类型未指定**：按“是否已有 ID”和“是否需要由服务生成目录 ID”选择；仍不确定时查询官方 ROS 资源目录或 `GetResourceType`。不要把两个类型当作新旧别名、替代或迁移对象。

## 字段与输出边界

以下边界来自已核实的官方 ROS schema 摘要；摘录未覆盖其他部署模式的条件必填项时，以对应资源定义为准，不把摘要缺失当成字段不存在。

### `ALIYUN::DataLakeFormation::Catalog`

- `Name` 是唯一必填输入。官方 `AllowedPattern` 为 `^[a-zA-Z][a-zA-Z0-9_]{1,255}$`，常见含义是以英文字母开头，后接 1–255 位英文字母、数字或下划线，总长度 2–256；纯数字、下划线开头或单字符名称不满足。
- `CatalogId` 只出现在返回值中，不是输入属性，不要写入 `Properties`。`ShareId` 既是可选输入，也是可用 `Fn::GetAtt` 读取的输出，不要因其是输入而误判不可输出。
- `IsShared`、`Options`、`ShareId`、`Type` 为可选输入。官方资源表将这些输入属性标记为“不允许更新”；需要变更时不要假设原地修改可行，应核对目标 schema 与服务端更新语义。
- `Options` 是 map，`Type` 是 string；官方摘要未给出内部键、层级或枚举。写入前先查询目标资源 schema，不按字段名或 API/SDK 参数推断。
- `Fn::GetAtt` 可用输出为 `CatalogId`、`IsShared`、`Name`、`Options`、`ShareId`、`Type`。读取其他属性或向该类型索取 `Description`、`LocationUri`、`Owner` 均未获核实。

### `ALIYUN::DLF::Catalog`

- `CatalogId` 必填。官方 `AllowedPattern` 原文为 `^[a-zA-Z][a-zA-Z0-9_]{1,255}`，末尾无 `$`。不要把另一类型的整串模式“修正”到本类型；精确校验以目标官方 schema 为准。
- 官方资源页说明 `CatalogId` 默认使用阿里云账号 ID，但 ROS schema 将其标记为必填；生成模板时仍应显式提供取值，是否可省略由当前 schema 与官方支持说明确认。
- `Description`、`LocationUri`、`Owner` 可选且允许更新；`CatalogId` 不允许更新。`Owner` 为负责人 principal 信息，留空时官方摘要记载由服务填充当前创建者身份；需要固定负责人时显式给出。
- `LocationUri` 的官方示例包括 `oss://dlf-test-oss-location/` 和 `/hdfs/hivedb/data` 一类地址。它们是常见示例，不是完整格式白名单；地址存在性、路径与访问权限由部署和运行时验证。
- `Fn::GetAtt` 输出仅 `CatalogId`；不要向该资源索取 `Name`、`Description`、`LocationUri` 或 `Owner`。

## 依赖与组合

- 两个官方 schema 均未列出必须先声明的 ROS 资源。`LocationUri` 指向 OSS 不等于必须同栈创建 OSS、RAM 或网络资源；是否创建这些资源由业务需求和对应资源 schema 决定。
- 同栈需要“先创建、后使用目录 ID”时，可让 `ALIYUN::DataLakeFormation::Catalog` 创建目录，再读取其 `CatalogId` 输出；这是按输入/输出组合，不是官方强制依赖。读取输出可用最短片段：`{"Fn::GetAtt": ["<Catalog资源逻辑ID>", "CatalogId"]}`。
- 官方摘要未说明资源 `Ref` 的返回值。已核实的输出优先使用 `Fn::GetAtt`；确需 `Ref` 语义时先查询目标资源 schema。
- ROS `Condition` 可以控制资源或输出是否生效，但不会改变必填字段、模式或输出列表。输出引用被条件化的 Catalog 资源时，应使用同一业务条件，避免资源未创建时仍解析其输出。
- 只写入需求明确、会改变业务结果或必填的属性，不为“补全”而添加可选字段。共享目录、目录类型和 `Options` 的组合语义未在本地摘要中展开，使用前查询官方完整定义。

## 容易踩什么坑

- 类型与必填字段错配：`Name` 不是 `ALIYUN::DLF::Catalog` 的输入，`CatalogId` 不是 `ALIYUN::DataLakeFormation::Catalog` 的输入。
- 跨类型混用属性：`Description`、`LocationUri`、`Owner` 不属于 `ALIYUN::DataLakeFormation::Catalog`；`IsShared`、`Options`、`ShareId`、`Type` 不属于 `ALIYUN::DLF::Catalog`。
- 把输出当输入，或向 `ALIYUN::DLF::Catalog` 索取未列出的输出属性。
- 把 `LocationUri` 示例当作完整枚举，或把控制台目录类型推断为 ROS `Type` / `Options` 取值。
- 两个标识模式的锚点不完全相同；查询和校验都锁定具体资源类型，不凭记忆互相套用。
- 离线 schema 核对不能证明 OSS 地址存在、DLF 权限满足、共享授权成功或目录可用。产品侧开通、配额与删除限制见[目录生命周期与运行边界](knowledge://clouds/aliyun/products/dlf/catalog-lifecycle.md)。

## 官方依据

- [ALIYUN::DLF::Catalog](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dlf-catalog#concept-79a919d)
- [ALIYUN::DataLakeFormation::Catalog](https://help.aliyun.com/zh/ros/developer-reference/aliyun-datalakeformation-catalog)
