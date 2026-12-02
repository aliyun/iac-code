# 函数计算 FC 3.0（FC3）ROS 产品参考

本页地址：`knowledge://clouds/aliyun/products/fc3/fc3.md`。适用于阿里云函数计算 FC 3.0 的 ROS 原生模板（`ROSTemplateFormatVersion: 2015-09-01`）编写与离线校验。资源边界：`ALIYUN::FC3::Function`、`ALIYUN::FC3::Trigger`；随栈创建执行角色时涉及 `ALIYUN::RAM::Role`。其余 FC3 资源类型与本页未列字段未覆盖，任务需要时先查询官方 ROS Schema 确认再写入模板。本页结论仅覆盖模板生成与离线校验，不宣称库存、权限、部署或运行时健康已验证。通用模板写法见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)，参数与 `AssociationProperty` 规范见 [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。

## 导航与查询顺序

- 资源边界与生命周期
- `ALIYUN::FC3::Function`（函数）：代码来源、运行时、执行角色、VPC 与日志
- `ALIYUN::FC3::Trigger`（触发器）：类型、名称引用与配置格式
- 引用规则：`Ref` 与 `Fn::GetAtt`
- 命名保留与最小属性原则
- 易错差异与必要校验
- 官方来源

查询顺序：生成或修改模板前先用 `read_file` 按 `knowledge://` 绝对地址阅读本页；本页或关联 Wiki 页缺页时，改用已有公共 Wiki 与文末官方来源，不得臆造字段。本页未覆盖或任务必需但未确认的字段（含嵌套层级、类型、枚举、`Ref` 返回值），查询对应资源类型的官方 ROS Schema（见文末来源），`TriggerConfig` 内部的 FC API 字段再查 FC API 文档；无法确认时在交付说明中写明未确认项，不得凭字段名或 API/SDK 参数推断 ROS 层级，也不得猜测取值。

## 资源边界与生命周期

- FC 3.0 的 ROS 资源族为 `ALIYUN::FC3::*`，不得套用其他版本的资源类型或字段层级。`ALIYUN::FC::*`（如 `ALIYUN::FC::Function`）是函数计算 2.0 的旧版资源族，与 FC3 不是同一 Schema，属性名不可跨族混用，也不得凭记忆或 API/SDK 参数互推 ROS 属性；旧族字段名须查其自身官方 Schema。例如代码包字段 FC3 为 `Code.OssBucketName` / `Code.OssObjectName`，不得把旧族写法套用到 FC3。
- 任务指定版本或资源类型时逐字遵循；未指定时按任务语义选择资源族，并核对该族官方 Schema。本页的资源类型约束只适用于本次涉及的函数计算资源，不据此删除模板中既有的非目标资源。
- `ALIYUN::FC3::Function` 是函数本体，承载代码来源、运行时、执行角色、网络与日志等配置；`ALIYUN::FC3::Trigger` 是函数的事件入口，通过 `Properties.FunctionName` 关联目标函数。两者生命周期相互独立，删除栈只影响栈内资源。
- 函数可以先于栈存在：为已有函数添加入口时只声明 Trigger，不在栈内重建函数；函数名用参数传入并以 `Ref` 引用，该参数的 `AssociationProperty` 取 `ALIYUN::FC3::Function::FunctionName`（关联控制台函数选择器）。
- 为同栈新建函数添加入口：Trigger 的 `FunctionName` 用 `Fn::GetAtt` 读取该函数资源的 `FunctionName` 属性，不要凭惯例改用 `Ref`（`Ref` 的返回值以官方 Schema 为准）。
- 触发器只声明事件入口；实际调用权限、用户代码与可达性仍由部署方验证。

## ALIYUN::FC3::Function（函数）

函数是独立生命周期资源：代码包、执行角色、VPC 配置均可引用已有资源，也可随栈新建。

### 常用属性（完整路径）

以下路径均相对资源的 `Properties`；`Code`、`VpcConfig` 是配置对象，`VSwitchIds` 是列表：

| 属性路径 | 说明 |
| --- | --- |
| `Properties.FunctionName` | 函数名，函数的标识。 |
| `Properties.Runtime` | 运行时标识（语言与版本），可用取值以官方 Schema 为准，按用户要求取值。 |
| `Properties.Handler` | 代码入口处理程序，格式依运行时约定（如 `<模块>.<函数>`），按用户要求取值。 |
| `Properties.Code.OssBucketName` | 代码包所在 OSS Bucket 名称。 |
| `Properties.Code.OssObjectName` | 代码包在 Bucket 中的对象键。 |
| `Properties.Role` | 执行角色的完整 ARN，函数代码借此获取临时凭证访问其他云资源。 |
| `Properties.VpcConfig.VpcId` | 函数接入的 VPC ID。 |
| `Properties.VpcConfig.SecurityGroupId` | 安全组 ID，须属于该 VPC。 |
| `Properties.VpcConfig.VSwitchIds` | 交换机 ID 列表，须属于该 VPC；即使只用一个交换机也必须写成列表。 |
| `Properties.InternetAccess` | 布尔值，函数公网出站开关；`false` 表示关闭公网出站。 |

### 代码来源

- 代码包可由 `Code.OssBucketName` 与 `Code.OssObjectName` 提供（OSS ZIP）。Bucket 必须与函数同地域，代码包由部署方预先准备且可读；模板只引用 Bucket/Object，不上传代码。
- `Code` 的子字段名固定为 `OssBucketName`、`OssObjectName`；不要套用其他资源或 API/SDK 的参数名，也不要按字段名猜测 ROS 层级。
- 其他代码来源方式本页未覆盖，需要时查询 `ALIYUN::FC3::Function` 官方 Schema 中 `Code` 的定义。

### 执行角色（Role）

- 使用已有角色：直接传入完整角色 ARN，值来自输入时用 `Ref` 引用对应参数；角色的信任策略与权限由部署方确认。
- 随栈新建角色：用 `ALIYUN::RAM::Role`，在 `AssumeRolePolicyDocument` 中信任函数计算服务，并按函数实际访问的资源授予最小权限；信任主体字符串以官方文档为准。
- 部署身份需具备传递角色（PassRole）权限；配置 VPC 时还涉及弹性网卡（ENI）管理授权与交换机剩余可用地址，均需在目标账号核实，模板生成与离线校验不能证明这些条件成立。

### VPC 与公网出站

- 函数需要访问 VPC 内资源时配置 `VpcConfig`；其中的交换机与安全组必须属于 `VpcConfig.VpcId` 指定的同一 VPC。
- `VSwitchIds` 是列表，使用哪些、几个交换机按用户要求填写；单交换机场景不构成产品全局限制。
- `InternetAccess` 控制函数对公网的出站，按用户要求开启或关闭；`InternetAccess: false` 关闭公网出站，其余出站路径与可达性由部署方在 VPC 内规划并验证。

### 日志等未覆盖字段

日志投递等本页未覆盖的配置，需要时查询 `ALIYUN::FC3::Function` 官方 Schema，确认字段名、类型与嵌套层级后，再按启用条件填写。

### 可引用输出

`Fn::GetAtt` 可取该资源的 `FunctionName`、`FunctionId`、`ARN`（注意 `ARN` 全大写）。属性名大小写敏感，其他属性以官方 Schema 为准。

### 最短结构示例（占位符）

```yaml
Properties:
  Code:
    OssBucketName: {Ref: <Bucket参数>}
    OssObjectName: {Ref: <对象键参数>}
  VpcConfig:
    VpcId: {Ref: <VPC参数>}
    VSwitchIds:
      - {Ref: <交换机参数>}
    SecurityGroupId: {Ref: <安全组参数>}
```

## ALIYUN::FC3::Trigger（触发器）

以下路径均相对资源的 `Properties`：

- `FunctionName`：目标函数名，引用方式见“资源边界与生命周期”和“引用规则”。
- `TriggerName`：触发器名称。
- `TriggerType`：触发器类型（如 `timer`、`http`），必须与 `TriggerConfig` 的内容配套。
- `TriggerConfig`：触发器配置。内部字段使用 FC API 的小驼峰命名（不是 ROS 大驼峰属性），完整路径如 `Properties.TriggerConfig.cronExpression`，与 ROS 顶层属性的大驼峰命名（如 `FunctionName`）是两层命名，不可混淆。该属性在 ROS 中的承载类型（嵌套对象或 JSON 字符串）以官方 `ALIYUN::FC3::Trigger` Schema 为准；若声明为 String，应传入序列化后的 JSON 字符串，不得凭 FC API 结构推断 ROS 属性类型。
  - `timer`（定时）：`cronExpression`（调度表达式，支持 `@every <间隔>` 形式的固定间隔写法，完整语法见官方 TimerTriggerConfig 结构文档）、`enable`（布尔，是否启用）、`payload`（可选字符串，随触发投递的自定义内容）。
  - `http`：常用 `authType`、`methods`。
- `InvocationRole`：可选，触发器调用函数时使用的角色 ARN，与函数自身的执行角色 `Role` 各有用途，不可互相替代。是否配置取决于用户要求与触发器类型，不默认补齐，也不应一律禁止。
- 可引用输出（`Fn::GetAtt` 属性）：`TriggerId`；HTTP 触发器另有 `UrlInternet`、`UrlIntranet`；其他属性以官方 Schema 为准。

`timer` 类型 `TriggerConfig` 的最短局部示例（占位符，仅示意层级与小驼峰字段）：

```json
"TriggerConfig": {
  "cronExpression": "<调度表达式>",
  "enable": true,
  "payload": "<可选字符串>"
}
```

## 引用规则：Ref 与 Fn::GetAtt

两者合法目标不同，分别适用，不得合并为同一组规则：

- `Ref`：可以引用已声明资源、已声明参数或支持的 ROS 伪参数（以 ROS 官方文档为准）。属性值来自输入时，用 `Ref` 引用对应参数。
- `Fn::GetAtt`：只能获取已声明资源的合法属性，形如 `{ "Fn::GetAtt": [ "<资源逻辑ID>", "<属性名>" ] }`；不能把参数或伪参数作为被取属性的资源，属性名必须来自该资源类型的官方 Schema。
- 来自输入或既有资源的值用参数加 `Ref` / `Fn::GetAtt` 引用，避免硬编码 ID；参数是否必填、有无默认值按用户要求设置。

## 命名保留与最小属性原则

- 用户明确指定的资源逻辑 ID、参数名与输出名必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。用户明确指定的 `AssociationProperty` 取值同样逐字保留，即使与参考表中的近似标识不同；其余取值查 [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md) 与官方文档。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值。本页介绍的可选能力（如 `InvocationRole`、`payload`、VPC 接入、公网出站）是否写入模板，以用户要求和启用条件为准。
- 保留用户指定的命名与未授权改动的既有内容。
- 任务必需但本页未确认的字段，查询对应官方 ROS Schema；无法确认时明确说明，不臆造字段或取值。

## 易错差异与必要校验

易错差异：

- FC3 与 FC 2.0 资源族 Schema 不同，属性不可跨族混用。
- `TriggerConfig` 内是小驼峰 FC API 字段（如 `cronExpression`、`enable`、`payload`、`authType`、`methods`），不要写成大驼峰，也不要让 `TriggerType` 与配置字段错配。
- `enable` 是布尔值，`payload` 是字符串，`VSwitchIds` 是列表，`InternetAccess` 是布尔值。
- OSS Bucket 与函数同地域；`VpcConfig` 中交换机、安全组与 `VpcId` 归属一致。
- 区分函数执行角色（`Role`）与触发器调用角色（`InvocationRole`），不要互相替代。

离线校验清单：

- 模板为合法 JSON/YAML，`ROSTemplateFormatVersion` 为 `2015-09-01`；资源类型与属性层级正确。
- 离线解析与校验 JSON 用环境已有的 Python3 `json` 模块（如 `json.load`）；不要依赖未安装的工具（如 `jq`）。
- `Ref` / `Fn::GetAtt` 的目标均已声明，且 `Fn::GetAtt` 的属性是对应资源的合法输出。
- 用户指定的逻辑 ID、参数名、输出名逐字一致；用户要求必填且无默认值的参数不设 `Default`。
- 只新增用户要求的资源与属性。
- 校验失败时，按报错定位到具体资源与属性路径，对照官方 Schema 只修正失败项，再重跑同一校验；不要为绕过校验删除用户要求的资源或属性。
- 离线校验不等同于部署验证：库存、权限、网络可达性与运行时健康需在目标账号部署时核实。

## 官方来源

- `ALIYUN::FC3::Function` ROS Schema：https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-function
- `ALIYUN::FC3::Trigger` ROS Schema：https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-trigger
- `ALIYUN::RAM::Role` ROS Schema：https://help.aliyun.com/zh/ros/developer-reference/aliyun-ram-role
- TimerTriggerConfig（FC API）：https://help.aliyun.com/zh/functioncompute/api-fc-2023-03-30-struct-timertriggerconfig
- HTTP 触发器概述：https://help.aliyun.com/zh/functioncompute/http-triggers-overview
- 函数计算访问其他云服务的授权：https://help.aliyun.com/zh/functioncompute/grant-function-compute-permissions-to-access-other-alibaba-cloud-services
