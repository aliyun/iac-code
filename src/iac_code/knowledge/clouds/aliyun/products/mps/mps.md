# 媒体处理 MPS ROS 资源参考

本页地址：`knowledge://clouds/aliyun/products/mps/mps.md`。

导航：适用范围 → 查证顺序 → 资源关系 → Pipeline 属性 → TranscodeJob 属性 → 编排示例 → 易错差异 → 通用规则 → 必要校验 → 官方来源。

## 适用范围

- 面向阿里云资源编排服务 ROS 原生模板（`ROSTemplateFormatVersion: 2015-09-01`）中媒体处理 MPS 资源的生成与离线校验，覆盖 `ALIYUN::MPS::Pipeline`（管道/队列）与 `ALIYUN::MPS::TranscodeJob`（转码作业）两类核心资源。
- 字段约束依据官方 ROS 资源定义与 GetResourceType 属性摘要（见文末「官方来源」）；本页仅支撑模板生成与离线校验，不代表云端库存、权限、部署结果或运行时健康已验证。
- 其他 MPS 资源类型或本页未展开的字段，应查询官方资源目录与目标资源的 GetResourceType 结果。

## 导航与查证顺序

1. 先读本页：资源用途、必填属性、枚举约束与资源间关系，见「资源关系与典型编排」及各资源属性表。
2. 字段级核实用 ROS `GetResourceType` 查询目标资源官方 schema：必填性、嵌套子字段、取值范围、输出属性；每个资源类型查询一次即可覆盖其全部属性，避免逐字段重复调用。
3. 离线摘要未覆盖或截断的字段（`NotifyConfig` 子字段、`Role` 取值格式、`Input`/`Outputs` 内部结构、`Speed` 与 `SpeedLevel` 的配套关系、`State` 中 `Paused` 的完整语义、`Input` 地域匹配完整规则）：编写前查询官方 schema 或「官方来源」中的资源页；不得凭字段名或 API/SDK 参数推断 ROS 属性层级；无法确认时在交付说明中如实注明。
4. 瞬时故障（`GetResourceType` 元数据返回 "temporarily unavailable"、文档搜索名称解析失败等）：短暂等待后原样重试同一调用一次；仍失败则如实报告并改用本页与离线官方摘要，不得据此判定 API 不受支持或改用臆测字段。确认处于离线环境（名称解析失败如 `Errno -3`）时，以本地知识库与离线官方摘要为准，不反复重试网络搜索。

## 资源关系与典型编排

- `ALIYUN::MPS::Pipeline` 创建 MPS 管道（队列），作业在管道中排队调度；官方描述 `State` 为 `Active` 时管道内作业可被 MPS 调度执行，`Paused` 的完整语义以官方定义核实。官方输出属性：`PipelineId`。
- `ALIYUN::MPS::TranscodeJob` 向指定管道提交转码作业；必填属性 `Properties.PipelineId`（string）指定作业所属管道，建立对管道的依赖。官方输出属性：`JobIds`。
- 两种常见编排模式：
  1. 使用已有管道：不声明 Pipeline 资源，`PipelineId` 直接填写真实管道 ID 字符串，或经 `Ref` 引用由调用方提供管道 ID 的 String 参数。
  2. 同模板新建管道并提交作业：先声明 Pipeline，再以 `{"Fn::GetAtt": ["<PipelineLogicalId>", "PipelineId"]}` 作为 TranscodeJob 的 `PipelineId` 属性值；该引用形成隐式依赖，ROS 按依赖顺序先创建管道再提交作业。
- 两类资源的输出属性（`PipelineId`、`JobIds`）均可经 `Fn::GetAtt` 写入模板 `Outputs` 段。
- 地域约束：输出 Bucket 必须与 MPS 服务同地域（见 `OutputLocation`）；输入 OSS 存在地域匹配约束，完整规则以官方定义核实（见 TranscodeJob 属性表）。
- 典型场景：声明管道 → 以 `Fn::GetAtt` 取 `PipelineId` → 声明 TranscodeJob 并填写 `Input`、`OutputBucket`、`Outputs` → 需要时以 `Fn::GetAtt` 取 `JobIds` 写入模板输出。

## ALIYUN::MPS::Pipeline 属性

用途：创建 MPS 管道（队列）。以下属性均位于该资源 `Properties` 下：

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `Name` | string | 是 | 管道名称；可含字母、数字及连字符（`-`）等特殊字符；最长 128 字节（按字节计，非字符数） |
| `NotifyConfig` | map | 否 | MNS 消息通知配置（队列或主题信息），为配置对象；需要 MNS 通知时启用，子字段未在离线摘要中展开，启用前对照官方定义核实 |
| `Role` | string | 否 | 指派给当前 RAM 用户的 RAM 角色（可在 RAM 控制台 Identities > Roles 查看）；完整取值格式以官方定义为准 |
| `Speed` | string | 否 | 管道类型枚举：`Boost`（倍速转码）、`Standard`（普通管道）、`NarrowBandHDV2`（窄带高清 2.0）、`AIVideoCover`（智能截图）；需要特定管道类型时填写 |
| `SpeedLevel` | integer | 否 | 管道级别，取值 1~3 |
| `State` | string | 否 | AllowedValues：`Active`、`Paused`；`Active` 时管道内作业可被调度执行，`Paused` 完整语义以官方文档为准 |

输出属性（`Fn::GetAtt` 可取）：`PipelineId`。

## ALIYUN::MPS::TranscodeJob 属性

用途：向指定管道提交转码作业。以下属性均位于该资源 `Properties` 下：

| 属性 | 类型 | 必填 | 约束与说明 |
| --- | --- | --- | --- |
| `Input` | map | 是 | 作业输入，为配置对象；`Input.Object` 值必须按 UTF-8 做 URL 编码；输入 OSS 存在地域匹配约束（官方摘要此处被截断，使用前对照资源定义核实完整规则）；其余子字段以官方 schema 为准 |
| `OutputBucket` | string | 是 | 存放输出文件的 OSS Bucket 名称，只填 bucket 名 |
| `Outputs` | list | 是 | 作业输出配置，为 Output 配置对象列表（JSON 数组），最多 30 项；列表项子字段以官方 schema 为准 |
| `PipelineId` | string | 是 | 管道 ID；已有管道可经 `Ref` 引用 String 参数，同模板声明的管道经 `Fn::GetAtt` 获取 |
| `OutputLocation` | string | 否 | 输出 Bucket 所在地域（OSS Region）；输出 Bucket 必须与媒体处理 MPS 服务处于同一地域 |

输出属性（`Fn::GetAtt` 可取）：`JobIds`。

传递与嵌套路径：

- `Properties.Input`（map）与 `Properties.Outputs`（list）既可在 `Properties` 中直接写 JSON 对象/数组，也可通过 `Json` 类型参数的 `Ref` 整体传入，由调用方提供完整结构。
- `Properties.Input.Object` 是输入配置对象中须 URL 编码的对象值；`Properties.Outputs` 的列表项为 Output 配置对象；`Properties.NotifyConfig` 是 Pipeline 的 MNS 配置对象。
- 需要填写内部字段时，先查询对应官方资源定义确认字段名与层级，不得按 MPS API/SDK 参数名猜测；API 层约束（如 URL 编码）只作为业务注意项，不改变 ROS 属性层级。

## 典型编排示例：通过管道提交转码任务

「新建管道并提交转码作业」的最短局部示例。尖括号内容均为占位符，实际模板必须替换；用户明确指定的资源逻辑 ID、参数名与输出名必须逐字保留。示例仅填充必填属性，可选属性仅在用户要求或满足启用条件时添加。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "<PipelineNameParam>": { "Type": "String" },
    "<JobInputParam>": { "Type": "Json" },
    "<OutputBucketParam>": { "Type": "String" },
    "<JobOutputsParam>": { "Type": "Json" }
  },
  "Resources": {
    "<PipelineLogicalId>": {
      "Type": "ALIYUN::MPS::Pipeline",
      "Properties": {
        "Name": { "Ref": "<PipelineNameParam>" }
      }
    },
    "<JobLogicalId>": {
      "Type": "ALIYUN::MPS::TranscodeJob",
      "Properties": {
        "Input": { "Ref": "<JobInputParam>" },
        "OutputBucket": { "Ref": "<OutputBucketParam>" },
        "Outputs": { "Ref": "<JobOutputsParam>" },
        "PipelineId": { "Fn::GetAtt": ["<PipelineLogicalId>", "PipelineId"] }
      }
    }
  },
  "Outputs": {
    "<JobIdsOutputName>": {
      "Value": { "Fn::GetAtt": ["<JobLogicalId>", "JobIds"] }
    }
  }
}
```

逐项校验要点：Pipeline 必填 `Name` 与 TranscodeJob 必填 `Input`、`OutputBucket`、`Outputs`、`PipelineId` 齐全；`Name` 经 `Ref` 引用已声明参数；`PipelineId` 经 `Fn::GetAtt` 取同模板管道的合法输出属性，形成资源依赖；模板输出经 `Fn::GetAtt` 取作业的 `JobIds`；如需同时输出管道 ID，经 `Fn::GetAtt` 取管道的 `PipelineId`。

使用已有管道时，去掉 Pipeline 资源及其名称参数，并将作业的 `PipelineId` 属性改为（`Properties` 局部片段）：

```json
{ "PipelineId": { "Ref": "<PipelineIdParam>" } }
```

其中 `<PipelineIdParam>` 为调用方提供的 String 参数。若选择将 `Input`/`Outputs` 直接内联写 JSON，须先经官方 schema 核实并补齐其必填子字段（`Input.Object` 须按 UTF-8 做 URL 编码），不得照抄占位符或凭 API 参数猜测子字段。

## 易错差异

- `Speed` 是管道类型枚举（`Boost`/`Standard`/`NarrowBandHDV2`/`AIVideoCover`），`SpeedLevel` 是 1~3 的整数级别，二者不可混淆；官方 ROS 定义中 Pipeline 仅 `Name` 必填，`Speed`/`SpeedLevel` 可选，勿凭 MPS OpenAPI 记忆改判必填性或枚举值。
- `Name` 上限按字节（128 字节）计，不是字符数；`Speed`、`State` 必须取官方枚举值且大小写一致。
- 需要管道 ID 时使用 `Fn::GetAtt` 获取官方输出属性 `PipelineId`，不要假设 `Ref` 管道资源即返回该 ID；如需以 `Ref` 获取返回值，先经官方 schema 确认。
- `Fn::GetAtt` 属性名不可混用：Pipeline → `PipelineId`，TranscodeJob → `JobIds`；不要虚构官方定义未列出的输出属性。
- `Input` 是 map，`Outputs` 是 list（最多 30 项）；不要把 `Outputs` 写成单个对象，也不要把 `Input` 写成字符串。
- `Properties.Outputs`（TranscodeJob 的作业输出配置列表）与模板顶层 `Outputs`（模板输出段）名称相同但层级与含义不同，勿混淆。
- `OutputBucket` 只承载 bucket 名，地域由 `OutputLocation` 表达；输出侧与 MPS 服务存在同地域约束。

## 通用生成与引用规则

- 逻辑 ID 逐字保留：用户明确指定的资源逻辑 ID 必须逐字保留，`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代；本页示例中的占位 ID 仅用于说明结构。用户指定的参数名、输出名同样逐字保留。
- `Ref` 的合法目标：已声明的资源、已声明的参数，或支持的 ROS 伪参数。
- `Fn::GetAtt` 的合法目标：仅限已声明资源的合法输出属性（如 Pipeline 的 `PipelineId`、TranscodeJob 的 `JobIds`）；参数与伪参数不能作为被取属性的资源。两个运算符的合法目标不同，不得合并为同一组规则。
- 属性取舍：生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值（如未要求时不写 `State`、`Speed`、`SpeedLevel`、`NotifyConfig`、`OutputLocation`）；可选能力可以介绍并说明启用条件，但不默认写入模板。
- 用户文字明确指定的取值、模式、版本或规格须显式写入对应 ROS 属性，即使等于服务默认值。
- 参数级元数据写在 `Parameters` 下对应参数的定义内，只按用户指定的字段和值填写：包括 `NoEcho`、`AllowedValues`（取值与顺序逐字保留）、`AssociationProperty` 与 `AssociationPropertyMetadata`；用户要求必填的参数不自行添加 `Default`，用户明确给出默认值时按指定填写。
- 条件编排（可选能力）：需要按环境/开关选择资源时，可在 `Conditions` 中用 `Fn::Equals` 比较参数引用与枚举值（如 `{"Fn::Equals": [{"Ref": "<ParamName>"}, "<EnumValue>"]}`），并在资源及对应输出上通过 `Condition` 关联同一条件；条件名、参数名与取值以用户要求为准。
- 资源类型与属性约束仅适用于所涉及的资源；修改模板时不得据此删除既有非目标资源，用户指定命名及未授权改动的部分必须保留。
- 任务必需但本页未确认的字段，按「导航与查证顺序」查询目标官方 schema；无法确认时如实说明，不得凭记忆推断 ROS 层级、枚举与必填性，不引入未经核实的参数值或云端效果承诺。

## 必要校验（离线）

1. 模板为合法 JSON，`ROSTemplateFormatVersion` 为 `2015-09-01`。
2. 资源类型逐字为 `ALIYUN::MPS::Pipeline` / `ALIYUN::MPS::TranscodeJob`；任务限定资源集合时，仅使用指定资源和输出。
3. 必填属性齐全：Pipeline 的 `Name`；TranscodeJob 的 `Input`、`OutputBucket`、`Outputs`、`PipelineId`。
4. 类型、枚举与范围符合属性表：`State` ∈ {`Active`, `Paused`}；`Speed` ∈ {`Boost`, `Standard`, `NarrowBandHDV2`, `AIVideoCover`}；`SpeedLevel` 1~3；`Outputs` 不超过 30 项；`Name` 不超过 128 字节；输出 Bucket 与 MPS 服务同地域，输入地域匹配规则以官方定义核实；`Input.Object` 经 UTF-8 URL 编码。
5. 引用核对（两个运算符分别检查）：`Ref` 目标为已声明资源/参数/支持的伪参数；`Fn::GetAtt` 目标为已声明资源且属性名为其合法输出属性（Pipeline 仅 `PipelineId`，TranscodeJob 仅 `JobIds`）。
6. 回读模板，逐项确认用户指定的逻辑 ID、参数名、输出名、引用表达式、条件与参数级元数据（如 `NoEcho`、`AllowedValues` 取值及顺序）逐字保留、未被示例名替代、无遗漏。
7. 未确认的嵌套字段已查询官方定义，或已明确说明未确认。
8. 以上仅完成模板生成与离线校验，不宣称云端库存、权限、部署或运行时健康已验证。

## 官方来源

- ALIYUN::MPS::Pipeline：https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-pipeline#concept-1f67278
- ALIYUN::MPS::TranscodeJob：https://help.aliyun.com/zh/ros/developer-reference/aliyun-mps-transcodejob
- 字段摘要来源：离线官方 ROS 资源目录与 GetResourceType 属性摘要；描述截断或未展开处已在文中标注，须按上文规则核对官方定义。
