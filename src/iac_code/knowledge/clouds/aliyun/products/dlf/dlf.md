# 数据湖构建 DLF（Data Lake Formation）ROS 资源参考

本页路径：`knowledge://clouds/aliyun/products/dlf/dlf.md`。数据湖构建 DLF（Data Lake Formation）提供数据湖元数据目录（Catalog）管理能力，在阿里云 ROS 原生模板中可通过 Catalog 资源以声明式方式创建并维护目录元数据。本页覆盖官方文档收录的两个 Catalog 资源类型：`ALIYUN::DLF::Catalog` 与 `ALIYUN::DataLakeFormation::Catalog`；其他 DLF 资源未在本页核实，需要时查询官方资源目录。本页知识仅支持模板生成与离线校验，不代表库存、权限、部署或运行时健康已验证。

## 导航

- 资源类型与对应关系：两个官方类型名的 schema 差异、选择规则与依赖关系。
- 常用字段与约束：分资源的输入属性、取值约束与输出属性。
- 易错差异：跨类型属性混用、输出列表与模式差异。
- 条件创建与依赖：ROS 通用条件机制的适用说明。
- 模板生成与引用规则：逻辑 ID 保留、Ref / Fn::GetAtt 合法目标与属性补齐边界。
- 查询顺序与临时故障重试：离线知识优先、官方 schema 查询时机与瞬时错误处理。
- 最短局部示例（占位符）：参数注入与条件创建的结构演示。
- 必要校验：交付前离线校验清单。
- 官方来源。

## 资源类型与对应关系

两个类型名均见于官方 ROS 资源目录，各有独立官方文档页，是属性 schema 各自独立的不同资源类型，不是可互换的别名；官方摘要未给出二者互为别名、替代或迁移的关系，不得自行改名或混用属性集：

| 资源类型 | 必填输入 | 可选输入 | Fn::GetAtt 输出属性 |
| --- | --- | --- | --- |
| `ALIYUN::DLF::Catalog` | `CatalogId` | `Description`、`LocationUri`、`Owner` | `CatalogId` |
| `ALIYUN::DataLakeFormation::Catalog` | `Name` | `IsShared`、`Options`、`ShareId`、`Type` | `CatalogId`、`IsShared`、`Name`、`Options`、`ShareId`、`Type` |

选择与依赖规则：

- 资源类型名按用户或任务指定逐字书写，不得自行替换为另一类型；未指定时先通过官方资源目录或 ROS `GetResourceType` 确认支持的类型名再选择。
- `ALIYUN::DataLakeFormation::Catalog`：以必填 `Name` 创建元数据目录，创建后可通过 `Fn::GetAtt` 获取 `CatalogId` 等输出。
- `ALIYUN::DLF::Catalog`：以必填 `CatalogId` 声明一个已知 ID 的目录，并维护其 `Description`、`LocationUri`、`Owner`。`CatalogId` 可直接给定已有目录 ID，也可引用创建资源的输出：`{"Fn::GetAtt": ["<创建资源逻辑ID>", "CatalogId"]}`，形成先创建、后维护的依赖。
- 典型场景：声明一个 Catalog 资源建立元数据目录，目录标识由调用方提供的参数注入，输出回读 `CatalogId`。
- 官方摘要未列出任一 Catalog 类型必须声明的前置资源，不得虚构资源依赖；资源间依赖通过 `Ref` / `Fn::GetAtt` 表达，被引用目标必须已在模板中声明。
- 官方摘要未说明各资源 `Ref` 的返回值；需要用 `Ref` 取资源返回值时，先查询目标官方 schema 或资源文档。

## 常用字段与约束

### ALIYUN::DLF::Catalog（按已知 ID 维护目录）

官方来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-dlf-catalog#concept-79a919d

输入属性（均位于资源 `Properties` 下）：

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `Properties.CatalogId` | string | 是 | 数据目录 ID。`AllowedPattern`：`^[a-zA-Z][a-zA-Z0-9_]{1,255}`（来源模式未含结尾 `$` 锚点，按原文照录）。 |
| `Properties.Description` | string | 否 | 数据目录描述。 |
| `Properties.LocationUri` | string | 否 | 存储位置 URI，OSS 地址格式，如 `oss://<bucket-name>/`；该地址的真实存在性与访问权限不属于模板离线校验范围。 |
| `Properties.Owner` | string | 否 | 负责人，principal 格式；留空时由服务自动填充当前创建者身份。 |

输出属性（`Fn::GetAtt`）：仅 `CatalogId`；不得索取未列出的属性（如 `Name`、`Description`）。

### ALIYUN::DataLakeFormation::Catalog（按名称创建目录）

官方来源：https://help.aliyun.com/zh/ros/developer-reference/aliyun-datalakeformation-catalog

输入属性（均位于资源 `Properties` 下）：

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `Properties.Name` | string | 是 | 数据目录名称。`AllowedPattern`：`^[a-zA-Z][a-zA-Z0-9_]{1,255}$`，以英文字母开头，后接 1–255 位英文字母、数字或下划线，总长度 2–256，整串匹配。 |
| `Properties.IsShared` | boolean | 否 | 是否为共享数据目录。 |
| `Properties.Options` | map | 否 | 配置参数（键值映射对象）；内部键与层级官方摘要未给出，使用前查询官方 schema。 |
| `Properties.ShareId` | string | 否 | 共享 ID；同时列于输出属性，可用 `Fn::GetAtt` 获取。 |
| `Properties.Type` | string | 否 | 数据目录类型；官方摘要未给出枚举值，使用前查询官方 schema。 |

输出属性（`Fn::GetAtt`）：`CatalogId`、`IsShared`、`Name`、`Options`、`ShareId`、`Type`。注意：`CatalogId` 对该类型仅是输出属性，不是输入属性，不要当作必填输入写入 `Properties`。

两处 `AllowedPattern` 按官方摘要分类型原样照录，二者略有差异（DLF 版末尾无 `$`，DataLakeFormation 版有）；校验时以目标类型自身的模式为准，不得凭记忆改写或跨类型套用，精确边界以目标官方 schema（ROS `GetResourceType`）为准。来源摘要未给出 `Type` 的枚举值与 `Options` 的内部键约束；任务必需时查询该类型官方 schema 确认，无法确认则在交付说明中注明，不得凭字段名或 API/SDK 参数推断取值与 ROS 层级。

## 易错差异

- 两种 Catalog 类型不可互换：一个必填 `Name`，另一个必填 `CatalogId`；类型与必填字段错配会导致校验失败。`Name` 不在 `ALIYUN::DLF::Catalog` 的输入属性列表中，`CatalogId` 不在 `ALIYUN::DataLakeFormation::Catalog` 的输入属性列表中，不得跨类型混用属性。
- 不要把 `CatalogId` 写入 `ALIYUN::DataLakeFormation::Catalog` 的 `Properties`（它只是输出）；也不要期望从 `ALIYUN::DLF::Catalog` 用 `Fn::GetAtt` 取 `Name`、`Description` 等（它仅输出 `CatalogId`）。
- `ShareId` 是 `ALIYUN::DataLakeFormation::Catalog` 的合法 `Fn::GetAtt` 输出，不要因它同时是可选输入属性而误判为不可输出。
- 两处模式均要求以英文字母开头、后接至少 1 位字母/数字/下划线；纯数字、下划线开头或单字符取值均不能满足模式。
- `Owner` 留空会自动填充创建者身份；需要指定负责人时必须显式给出 principal 格式取值。

## 条件创建与依赖

条件创建是 ROS 通用机制，并非 DLF 特有约束，不得把个别场景的选择推广为产品全局限制：在 `Conditions` 中定义条件（如 `Fn::Equals` 比较 `{"Ref": "<参数名>"}` 与某个允许值），再在资源与输出上按需挂 `Condition`。用户明确指定参数 `AllowedValues` 时，其取值应与各条件比较值一致；条件名、比较值与操作数顺序以用户明确指定为准。最短局部结构见「最短局部示例」第二例。

## 模板生成与引用规则

- 逻辑 ID 保留：用户明确指定的资源逻辑 ID 必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。用户指定的参数名、输出名同样逐字保留。
- `Ref` 的合法目标：已声明资源、已声明参数或支持的 ROS 伪参数。
- `Fn::GetAtt`：只能获取已声明资源的合法输出属性（以对应类型的输出属性列表为准）；参数与伪参数不能作为被取属性的资源。两个运算符的合法目标集合不同，不得合并为同一组规则。
- 属性补齐边界：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；可选能力（如 `Description`、`LocationUri`、`Owner`、`IsShared`、`Options`、`ShareId`、`Type`）可以介绍，但仅在用户要求或满足启用条件时写入。
- 用户以文字明确指定的资源模式、版本或规格，必须显式写入对应 ROS 属性，即使取值等于服务默认值。
- 参数全部由调用方提供且用户未指定默认值或取值约束时，不自行添加 `Default`、`AllowedValues` 等预设；用户明确指定 `AllowedValues` 时按指定顺序与取值写入。
- `AssociationProperty` 与 `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内（完整路径 `Parameters.<参数名>.AssociationProperty`、`Parameters.<参数名>.AssociationPropertyMetadata`），只按用户明确指定的字段和值填写，不自行添加。
- 每个资源显式声明 `Properties`，必填属性写在 `Properties` 内。
- 修改边界：本页资源类型约束仅适用于所涉及的目标资源；修改既有模板时不得据此删除既有非目标资源，用户指定保留的内容与未授权改动的部分必须原样保留。
- 未确认字段：官方摘要未覆盖的嵌套键、枚举、`Ref` 返回值等，在需要时查询目标官方 schema 或官方资源文档；无法确认时在交付中明确说明，不得臆造取值、产品范围或部署能力。

## 查询顺序与临时故障重试

1. 先读本页与随任务提供的离线官方产品知识；已核实的字段直接采用；两种类型的属性集不可互换。
2. 任务必需但本页未覆盖或无法确认的字段（如 `Options` 内部键、`Type` 枚举值、版本差异），查询 ROS `GetResourceType` 元数据或对应官方资源文档（来源见各资源小节）；仍无法确认时，在交付说明中注明未确认项。
3. 离线环境下文档搜索或网页抓取出现域名解析失败时，不要反复重试，改用已提供的离线官方知识与任务给定约束。
4. ROS/`GetResourceType` 元数据提示「temporarily unavailable」等瞬时错误时，短暂等待后对同一调用重试一次；仍失败则如实报告临时故障，改用已核实的离线来源继续，不得据此断言 API 或资源类型不受支持，也不得改用未核实的字段值。

## 最短局部示例（占位符）

以下仅演示结构，`<...>` 为占位符，非完整模板答案；实际逻辑 ID、参数名、输出名以用户指定为准并逐字保留。

参数注入目录标识并回读输出（`ALIYUN::DLF::Catalog`）：

```json
{
  "Parameters": {
    "<参数名>": { "Type": "String" }
  },
  "Resources": {
    "<资源逻辑ID>": {
      "Type": "ALIYUN::DLF::Catalog",
      "Properties": {
        "CatalogId": { "Ref": "<参数名>" }
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Value": { "Fn::GetAtt": ["<资源逻辑ID>", "CatalogId"] }
    }
  }
}
```

条件创建与条件输出片段（`ALIYUN::DataLakeFormation::Catalog`）。使用时替换尖括号内的占位符，并声明引用的参数：

```json
{
  "Conditions": {
    "<条件名>": { "Fn::Equals": [{ "Ref": "<参数名>" }, "<允许值>"] }
  },
  "Resources": {
    "<资源逻辑ID>": {
      "Type": "ALIYUN::DataLakeFormation::Catalog",
      "Condition": "<条件名>",
      "Properties": { "Name": { "Ref": "<名称参数名>" } }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Condition": "<条件名>",
      "Value": { "Fn::GetAtt": ["<资源逻辑ID>", "ShareId"] }
    }
  }
}
```

`CatalogId` / `Name` 的实参值须满足对应类型的 `AllowedPattern`；`Fn::GetAtt` 的属性名必须在该资源的可用输出属性列表内；`Condition` 引用的条件名必须已在 `Conditions` 中定义。

## 必要校验

交付前离线检查：

1. 模板 JSON 可解析，含 `ROSTemplateFormatVersion`（如 `"2015-09-01"`）；资源 `Type` 与官方类型名逐字一致，未混用两个 Catalog 类型的属性，未引入该类型未记载的属性。
2. 必填属性齐全且与资源类型匹配：`ALIYUN::DLF::Catalog` 的 `CatalogId`、`ALIYUN::DataLakeFormation::Catalog` 的 `Name`，且取值满足各自 `AllowedPattern`。
3. 所有 `Ref` 目标为已声明资源、已声明参数或支持的伪参数；`Fn::GetAtt` 的资源已声明且属性在其输出列表内。
4. `Condition` 引用的条件名已在 `Conditions` 定义；`Fn::Equals` 操作数与参数 `AllowedValues` 同用户指定一致。
5. 用户指定的资源逻辑 ID、参数名、输出名及引用表达式逐项核对一致，无改名或后缀。

适用性声明：本页与上述检查仅覆盖模板声明与离线校验；离线校验通过不代表部署成功，不表示库存、权限、部署或运行时健康已验证。

## 官方来源

- `ALIYUN::DLF::Catalog`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-dlf-catalog#concept-79a919d
- `ALIYUN::DataLakeFormation::Catalog`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-datalakeformation-catalog
- 字段摘要来自 ROS 资源目录与 GetResourceType 属性摘要（离线官方材料）；未覆盖字段与版本差异以查询目标官方 schema 的结果为准。