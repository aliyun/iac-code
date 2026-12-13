# 创建与维护数据目录（DLF Catalog）

何时采用：生成或修改含 `ALIYUN::DLF::Catalog` 或 `ALIYUN::DataLakeFormation::Catalog` 的模板前，核对必填属性、取值模式与可用输出，编写 `Ref` / `Fn::GetAtt` 引用或条件创建；或排查「属性不存在、输出取不到、模式校验失败」类离线校验错误。类型选型结论见[DLF 产品入口](knowledge://clouds/aliyun/products/dlf/dlf.md)；栈更新中的属性变更排查见[数据目录变更与配置排查](knowledge://clouds/aliyun/products/dlf/catalog-update-troubleshooting.md)。

## 按名称创建目录（ALIYUN::DataLakeFormation::Catalog）

官方 schema：https://help.aliyun.com/zh/ros/developer-reference/aliyun-datalakeformation-catalog

- `Name`（必填，string）：`AllowedPattern` 为 `^[a-zA-Z][a-zA-Z0-9_]{1,255}$`，以英文字母开头，后接 1–255 位英文字母、数字或下划线，总长度 2–256，整串匹配。
- `IsShared`（可选，boolean）：是否为共享数据目录。
- `Options`（可选，map）：配置参数键值映射；内部键与层级官方摘要未给出，使用前查询官方 schema。
- `ShareId`（可选，string）：共享 ID；同时列于输出属性，可用 `Fn::GetAtt` 获取，不要因其可输入而误判为不可输出。
- `Type`（可选，string）：目录类型；官方摘要未给出枚举值，使用前查询官方 schema，不得凭字段名或 API/SDK 参数推断取值与 ROS 层级。
- 输出（`Fn::GetAtt`）：`CatalogId`、`IsShared`、`Name`、`Options`、`ShareId`、`Type`。`CatalogId` 对该类型仅是输出属性，不是输入属性，不要当作必填输入写入 `Properties`。

## 按已知 ID 声明与维护目录（ALIYUN::DLF::Catalog）

官方 schema：https://help.aliyun.com/zh/ros/developer-reference/aliyun-dlf-catalog

- `CatalogId`（必填，string）：数据库分类命名空间，官方描述默认使用阿里云账号 ID，填写前先确认目标命名空间。`AllowedPattern` 按官方摘要为 `^[a-zA-Z][a-zA-Z0-9_]{1,255}`（来源模式未含结尾 `$` 锚点，按原文照录，不得凭记忆改写）。该属性不允许更新，变更处置见排查专题。
- `Description`（可选，string）：目录描述。
- `LocationUri`（可选，string）：位置详情。常见示例：`/hdfs/hivedb/data`（官方属性表示例）与 `oss://dlf-test-oss-location/`（GetResourceType 摘要示例）；示例不是格式枚举或校验白名单，完整约束以官方 schema 为准。地址的真实存在性与访问权限不属于模板离线核对范围。
- `Owner`（可选，string）：负责人，principal 格式；留空时由服务自动填充当前创建者身份，需要指定负责人时必须显式给出取值。
- 输出（`Fn::GetAtt`）：仅 `CatalogId`；不得索取 `Name`、`Description` 等未列出的属性。
- `Description`、`LocationUri`、`Owner` 官方标注允许更新，可原地维护；逐项可更新性与变更分流见排查专题。

## 先创建后维护的依赖写法

先用 `ALIYUN::DataLakeFormation::Catalog` 创建目录、再用 `ALIYUN::DLF::Catalog` 维护时，维护资源的 `CatalogId` 引用创建资源的输出，形成先创建、后维护的依赖（最短局部片段，占位符按实际逻辑 ID 替换）：

```json
"CatalogId": { "Fn::GetAtt": ["<创建资源逻辑ID>", "CatalogId"] }
```

`CatalogId` 也可由调用方参数经 `{"Ref": "<参数名>"}` 注入，输出回读可用 `"Value": { "Fn::GetAtt": ["<资源逻辑ID>", "CatalogId"] }`。官方摘要未列出任一 Catalog 类型必须声明的前置资源，不得虚构资源依赖；被引用资源或参数必须已在模板中声明，实参取值须满足目标类型自身的 `AllowedPattern`。

## 引用与输出的合法目标

- `Ref` 的合法目标：已声明资源、已声明参数或支持的 ROS 伪参数。官方摘要未说明两类型 `Ref` 的资源返回值，需要时先查目标官方 schema 或资源文档。
- `Fn::GetAtt` 只能获取已声明资源的合法输出属性（以该类型的输出列表为准）；参数与伪参数不能作为被取属性的资源目标。两个函数的合法目标集合不同，不得合并为同一组规则。

## 条件创建（ROS 通用机制）

条件创建是 ROS 通用机制，并非 DLF 特有约束：在 `Conditions` 中定义条件，再在资源与输出上按需挂 `"Condition": "<条件名>"`；引用的条件名必须已在 `Conditions` 中定义。最短局部片段（占位符）：

```json
"Conditions": { "<条件名>": { "Fn::Equals": [{ "Ref": "<参数名>" }, "<允许值>"] } }
```

用户明确指定参数 `AllowedValues` 时，其取值应与各条件比较值一致；条件名、比较值与操作数顺序以需求明确指定为准，不得把个别场景的选择推广为产品全局限制。

## 易错边界

- 两类属性集不可互换：`Name` 不在 `ALIYUN::DLF::Catalog` 的输入属性中，`CatalogId` 不在 `ALIYUN::DataLakeFormation::Catalog` 的输入属性中；类型与必填字段错配会导致校验失败。
- 两处 `AllowedPattern` 略有差异（DLF 版末尾无 `$`，DataLakeFormation 版有），校验以目标类型自身模式为准，不得凭记忆改写或跨类型套用；精确边界以目标官方 schema（ROS `GetResourceType`）为准。
- 两处模式均要求以英文字母开头、后接至少 1 位字母/数字/下划线；纯数字、下划线开头或单字符取值均不能满足模式。

## 未确认字段与补齐边界

- `Options` 内部键、`Type` 枚举值、资源 `Ref` 返回值及其他官方摘要未覆盖的内容：任务必需时查询 ROS `GetResourceType` 元数据或对应官方资源文档（链接见上）；仍无法确认时在交付说明中注明未确认项，不得臆造取值、产品范围或部署能力。
- 属性补齐边界：仅补充需求要求、必填或条件必填的属性，不主动补齐可选默认值；可选能力（如 `IsShared`、`Options`、`ShareId`、`Type`）仅在需求要求或满足启用条件时写入。
