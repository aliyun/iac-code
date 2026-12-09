# 函数计算 FC 3.0（FC3）ROS 参考

函数计算（Function Compute，FC）是事件驱动的全托管 Serverless 计算服务：函数由事件（HTTP 请求、定时器、消息队列、对象存储事件等）触发执行，按量弹性伸缩。FC 3.0 移除服务概念，函数成为一级实体，执行角色、日志、VPC 网络与公网出站直接在函数级别配置；触发器、异步调用配置、并发配置等是各自独立生命周期的资源，通过 `FunctionName` 附着到函数，可分别声明、更新和删除。函数可以随栈新建，也可以是账号中已存在的函数；后者不在模板中声明 Function 资源，只声明挂接到它的入口或配置资源。本页按资源组织关系、字段约束、条件规则与可引用输出，供生成与修改 ROS 模板（`ROSTemplateFormatVersion: "2015-09-01"`）及离线校验逐项核对；账号内资源库存、权限、配额、部署结果与运行时可达性需由部署方在目标账号核实。

来源：[FC 3.0 与 2.0 版本差异](https://help.aliyun.com/zh/functioncompute/feature-updates-in-function-compute-3)、[什么是函数计算](https://help.aliyun.com/zh/functioncompute/fc/)。

## 资源边界与选型

FC 3.0 与 FC 2.0 是两套资源体系：FC 3.0 使用 `ALIYUN::FC3::*`，函数直接作为顶层资源声明，没有 Service 层级；旧版使用 `ALIYUN::FC::*`（含 `ALIYUN::FC::Service`、`ALIYUN::FC::Function` 等），其中 `ALIYUN::FC::Function` 必须从属于 `ALIYUN::FC::Service`。两套类型的属性结构不可混用，也不要在 FC3 模板中声明 Service。FC3 的角色、日志、VPC 配置都落在 `ALIYUN::FC3::Function` 上；Trigger、AsyncInvokeConfig、ConcurrencyConfig 均通过 `FunctionName` 直连目标函数，不存在 Service 中转。

只读查询用 `DATASOURCE::*` 数据源类型：它只读取账号中已有对象的信息，不创建或修改云资源，与 `ALIYUN::FC3::*`、`ALIYUN::FC::*` 管理资源不是同一层。`DATASOURCE::FC::Aliases` 属于 `DATASOURCE::FC` 命名空间，按 `ServiceName` 查询该服务下的别名；它不是 `ALIYUN::FC::*` 管理资源，因此“FC3 管理资源只用 `ALIYUN::FC3::*`、不要在 FC3 模板中声明 Service”的约束不适用于这类只读查询，但也不要在查询模板里顺带声明服务或函数管理资源。

常用 FC3 资源类型（已按官方类型页核对，非穷尽清单；完整清单见 [FC3 资源索引](https://help.aliyun.com/zh/ros/fc3-resources)与[资源类型索引](https://help.aliyun.com/zh/ros/developer-reference/list-of-resource-types-by-service)）：

| 资源类型 | 用途 |
|---|---|
| `ALIYUN::FC3::Function` | 创建函数：代码、运行时、执行角色、日志、VPC |
| `ALIYUN::FC3::Trigger` | 创建函数触发器（事件入口） |
| `ALIYUN::FC3::AsyncInvokeConfig` | 配置函数异步调用行为（任务模式、重试、成功/失败目标） |
| `ALIYUN::FC3::ConcurrencyConfig` | 配置函数预留并发（并发额度预留，不是预留实例） |
| `ALIYUN::FC3::ProvisionConfig` | 创建预留配置（预留实例，定时与指标追踪弹性策略） |
| `ALIYUN::FC3::CustomDomain` | 创建自定义域名（路由、证书等） |
| `ALIYUN::FC3::FunctionVersion` | 发布函数版本 |
| `ALIYUN::FC3::FunctionInvoker` | 部署时主动执行函数 |
| `ALIYUN::FC3::VpcBinding` | 官方类型页存在；字段未在本页核对，使用前查官方 Schema |
| `ALIYUN::FC3::LayerVersion` | 创建层版本（FC3 命名空间；字段未在本页核对，使用前查官方 Schema） |

选型要点：

- 函数本体用 `Function`；定时或事件驱动调用函数用 `Trigger`；调整异步调用的重试与成功/失败回调行为用 `AsyncInvokeConfig`；限制/预留某函数的并发额度用 `ConcurrencyConfig`；消除冷启动的预留实例与弹性伸缩策略用 `ProvisionConfig`。
- `Trigger`、`AsyncInvokeConfig`、`ConcurrencyConfig` 都只通过 `FunctionName` 定位目标函数，不要求函数在同一栈内创建：面向已有函数时，函数名通常由参数传入并用 `Ref` 引用，不要虚构 Function 资源；面向同栈新建函数时，用 `Fn::GetAtt` 读取函数资源的 `FunctionName`。
- 触发器与配置资源只声明入口或策略；实际调用权限、用户代码行为与网络可达性由部署方在目标账号验证，模板生成与离线校验不能替代这些验证。
- 只需读取已有服务下的别名名称（服务已存在且不在本栈创建）时用 `DATASOURCE::FC::Aliases`；不要为查询而声明服务或函数管理资源，也不要把管理资源的属性名当作数据源的返回值。
- 需要把公共依赖打包成层供函数复用时，先确认目标命名空间：旧版体系用 `ALIYUN::FC::Layer`（见下文该资源章节），FC3 命名空间下的层版本类型是 `ALIYUN::FC3::LayerVersion`（字段未在本页核对）。函数侧的层引用写在 `ALIYUN::FC3::Function` 的 `Properties.Layers`，其列表项格式以该资源官方 Schema 为准，不要用层资源的输入字段替代。
- 用户明确要求创建旧版 FC 2.0 层（Layer）时，使用 `ALIYUN::FC::Layer`（见下文专节）；层资源独立声明，创建层不需要为其声明 Service，也不要把 FC3 属性结构套用到该类型。
- 用户明确要求为旧版 FC 2.0 已有函数创建预留实例配置时，使用 `ALIYUN::FC::ProvisionConfig`（见下文专节）；它通过 `ServiceName`/`FunctionName`/`Qualifier` 定位目标，与以 `FunctionName` 定位函数、可选用 `Qualifier` 指定别名的 `ALIYUN::FC3::ProvisionConfig` 是两套类型体系，字段不可混用。
- 用户明确要求为旧版 FC 2.0 已有服务发布版本时，使用 `ALIYUN::FC::Version`（见下文专节）；它通过 `ServiceName` 定位目标服务，与 FC3 命名空间下发布函数版本的 `ALIYUN::FC3::FunctionVersion` 是两套类型体系，字段不可混用。

## 通用模板规则

- 逻辑 ID 逐字保留：用户明确指定的资源逻辑 ID 必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。用户指定的参数名、输出名及未授权改动的内容同样一律保留。本页示例中的占位符不是任何场景的默认名称。
- `Ref` 的合法目标：模板中已声明的资源、已声明的参数，以及支持的 ROS 伪参数；引用资源时返回该资源的默认返回值（如名称或 ID）。
- `Fn::GetAtt` 只能获取已声明资源在官方 Schema“返回值 Fn::GetAtt”列表中列出的合法属性，不能把参数或伪参数作为被取属性的资源。两类运算符的合法目标集合不同，不可混为一谈。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选属性的默认值；用户明确要求写出的模式、版本或规格即使等于服务默认值也应显式写入。本页介绍的常用可选能力仅在用户要求或启用条件满足时写入。
- 只读数据源（`DATASOURCE::*`）同样是已声明资源：必须显式写出 `Properties` 并补齐必填输入；对其 `Fn::GetAtt` 只能取该类型官方返回值列表中的属性（如 `DATASOURCE::FC::Aliases` 的 `AliasNames`、`Aliases`），不能套用管理资源的属性名。数据源返回内容取决于账号现状，离线校验只能核对结构与引用，不能证明查询结果非空。
- 参数元数据 `AssociationProperty` / `AssociationPropertyMetadata` 位于 `Parameters` 下对应参数的定义内，只按用户指定的字段和值填写。选择已有 FC 3.0 函数名可使用 `AssociationProperty: ALIYUN::FC3::Function::FunctionName`（控制台据此查询新版函数计算的函数信息；该关联属性支持 `RegionId`、`Prefix` 等元数据，见 FC3 资源索引）。
- 嵌套字段必须按官方 ROS Schema 的层级书写：区分资源 `Properties` 顶层属性、配置对象（Map）子字段与列表项，不得凭字段名或 FC API/SDK 参数名推断 ROS 层级。任务必需但本页未覆盖或存在版本差异的字段，应查询目标官方 ROS Schema（见“查询顺序与离线核对清单”）；仍无法确认时在交付说明中如实注明，不得猜测取值或层级。

参数定义最短局部示例（占位符；`Type` 与 `AssociationProperty` 同级，都在该参数自己的定义内，不放在模板级 `Metadata` 或资源 `Properties` 里；用户未要求默认值时不写 `Default`）：

```json
{
  "<参数名>": {
    "Type": "String",
    "AssociationProperty": "<关联属性，如 ALIYUN::FC3::Function::FunctionName>"
  }
}
```

## 条件控制与输出引用（最小片段）

需要按调用方输入决定是否创建资源、是否输出某个值，或让属性取值随环境切换时，用模板顶层 `Conditions` 定义条件，再在资源或输出处关联。规则（官方 ROS 条件与 `Fn::If` 文档）：

- 每个条件在 `Conditions` 下以字符串条件名定义，同名条件在一个模板内不能重复；条件定义的最外层函数只能是 `Fn::Equals`、`Fn::And`、`Fn::Or`、`Fn::Not` 之一，条件内部可引用其他条件、参数值或映射。
- `Fn::If`、`Fn::Select`、`Fn::Join`、`Fn::Calculate`、`Ref` 等不能作为条件定义的最外层函数。`Fn::If` 用在 `Resources` 与 `Outputs` 的属性值处，声明为 `{"Fn::If": ["<条件名>", <条件为真的值>, <条件为假的值>]}`，三个元素依次是条件名、真值、假值；不需要该属性时对应分支写 `{"Ref": "ALIYUN::NoValue"}` 以删除该属性。
- 资源与输出都支持 `Condition` 字段，值为已定义的条件名：条件为假时该资源不创建、该输出不输出。
- 条件不改变引用合法性：`Ref` 仍只能引用已声明资源、已声明参数或支持的伪参数，`Fn::GetAtt` 仍只能取已声明资源在官方返回值列表中的属性，不能把条件名、参数或伪参数当作被取属性的资源。若输出引用的资源带 `Condition`，该输出应带同一条件，或用 `Fn::If` 给出条件为假时的分支，避免条件为假时引用未创建的资源。
- 条件名、函数名与操作数顺序按用户要求逐字保留（例如用户指定 `Fn::Equals` 的两个操作数顺序时不要自行调换）；用户未要求时不主动添加条件、环境分支或 `Default`；用户要求为每个环境值声明条件时，即使没有资源或输出引用该条件，也逐项声明并核对。
- 条件成立与否依赖调用方传入的参数值，离线校验只能核对条件表达式结构与引用，不能证明部署时走哪个分支。
- 环境开关参数：用户要求用必填字符串参数在若干固定取值中选择环境时，`Required: true` 与 `AllowedValues` 都写在 `Parameters` 下该参数自己的定义内；`AllowedValues` 按用户给出的取值与顺序逐项列出，部署时传入列表外的值会被拒绝。它们是参数级输入约束，不替代资源属性自身的长度、正则等约束，用户未要求必填时不主动写 `Required: true`。
- `Fn::Equals` 只比较两个操作数是否相等，操作数先后不影响相等判断本身，两种顺序都合法；但用户指定顺序时必须逐字按用户要求写，不要参照任何示例自行调换。

最小局部片段（占位符，非完整模板）。示例属性为字符串类型，替换为其他属性时按其 ROS 类型声明参数。

```json
{
  "Parameters": {
    "<开关参数名>": {"Type": "String"},
    "<属性参数名>": {"Type": "String"}
  },
  "Conditions": {
    "<条件名>": {"Fn::Equals": ["<期望取值>", {"Ref": "<开关参数名>"}]}
  },
  "Resources": {
    "<资源逻辑ID>": {
      "Type": "<资源类型>",
      "Condition": "<条件名>",
      "Properties": {
        "<必填属性名>": {"Ref": "<属性参数名>"}
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Condition": "<条件名>",
      "Value": {"Fn::GetAtt": ["<资源逻辑ID>", "<该资源官方返回值属性>"]}
    }
  }
}
```

上例中输出与资源使用同一个条件，因此条件为假时二者同时不生效；若希望输出始终存在，可去掉输出的 `Condition`，把 `Value` 改为 `{"Fn::If": ["<条件名>", {"Fn::GetAtt": ["<资源逻辑ID>", "<该资源官方返回值属性>"]}, "<条件为假时的替代值>"]}`，替代值只能来自参数、字面量或其他已声明资源的合法引用。

来源：[条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)、[Fn::If](https://help.aliyun.com/zh/ros/user-guide/function-if)、[Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。

## ALIYUN::FC3::Function（函数本体）

函数本体。必填属性（官方属性表）：

| 属性 | 类型 | 约束 |
|---|---|---|
| `FunctionName` | String | 只能包含字母、数字、下划线（_）和短划线（-），不能以数字、短划线开头，长度 1~64 |
| `Handler` | String | 函数执行入口，格式随运行时而定（如 `文件名.方法名`），需与代码包中的实际入口一致 |
| `Runtime` | String | 运行时环境，枚举见下 |

`Runtime` 官方 Schema 列出的取值包括：`nodejs20`、`python3.10`、`java11`、`custom`、`custom.debian10` 和 `custom-container`。使用前核对目标 ROS schema 与 [FC 运行时文档](https://help.aliyun.com/zh/functioncompute/api-fc-2023-03-30-struct-createfunctioninput) 中的当前支持范围。自定义运行时需配合 `CustomRuntimeConfig`（如 `Command`、`Args`、`Port`）；容器镜像形态使用 `custom-container` 类运行时。

### 代码来源（条件必填）

`Properties.Code`（Map）与 `Properties.CustomContainerConfig`（Map）二选一：ZIP 代码包方式配置 `Code`；自定义容器镜像方式配置 `CustomContainerConfig`，字段见官方 Schema。`Code` 嵌套字段均为 String，完整路径在 `Properties.Code` 下：

- `Code.OssBucketName` + `Code.OssObjectName`：引用 OSS 中的代码 ZIP 包。Bucket 应与函数同地域，代码包由部署方预先上传并保证可读；模板只引用其名称/对象键，不代传代码。
- `Code.ZipFile`：代码 ZIP 包的 Base64 编码。
- `Code.SourceCode`：直接提供函数代码（内联源码字符串）。
- `Code.Checksum`（可选）：代码包校验值，官方属性表描述为 CRC-64，提供后函数计算会校验一致性；精确语义以目标官方 Schema 为准。

### 执行角色

- `Properties.Role`（String，可选）：用户授权给函数计算的 RAM 角色 ARN。设置后函数计算扮演该角色生成临时访问凭证，供函数代码访问 OSS、表格存储等云服务。
- 使用已有角色时直接传完整 ARN（可来自参数 `Ref`）；随栈新建时用 `ALIYUN::RAM::Role`，`AssumeRolePolicyDocument` 信任函数计算服务（fc.aliyuncs.com），并按函数实际访问的资源授最小权限。
- 注意区分：`Role` 是函数代码的运行身份，触发器的 `InvocationRole` 是事件源调用函数的身份，两者用途不同，不能互相替代。
- 部署身份的传递角色（PassRole）权限、ENI 管理授权及交换机剩余可用地址需在目标账号核实，模板离线校验不能证明这些前提成立。

### 日志配置

`Properties.LogConfig`（Map，可选）：将函数日志投递到日志服务 SLS。内层字段（完整路径在 `Properties.LogConfig` 下，均可选，仅在用户要求相应日志能力时写入）：

- `LogConfig.Project`（String）：日志服务 Project 名称。
- `LogConfig.Logstore`（String）：日志库名称。
- `LogConfig.LogBeginRule`（String）：日志行首匹配规则。
- `LogConfig.EnableInstanceMetrics`（Boolean）：实例级指标开关，默认 `false`。
- `LogConfig.EnableRequestMetrics`（Boolean）：请求级指标开关，默认 `true`。

Project 与 Logstore 是独立的 SLS 资源，需预先存在或随栈创建；未配置 LogConfig 时不要假设日志已接入 SLS，按配置投递日志的授权由部署方确认。

### VPC 与公网出站

- `Properties.VpcConfig`（Map，可选）：配置后函数可访问指定 VPC 内资源。官方语法仅含三个嵌套字段：`VpcConfig.VpcId`（String）、`VpcConfig.VSwitchIds`（List，交换机 ID 列表）、`VpcConfig.SecurityGroupId`（String）。交换机与安全组必须属于同一选定 VPC；按需求提供全部或部分交换机，不要自行扩充列表。
- `Properties.InternetAccess`（Boolean，可选，默认 `true`）：函数对公网出站的开关，是 `Properties` 的顶层属性，不在 `VpcConfig` 内；它与 VPC 内资源访问、HTTP 触发器的公网访问地址是不同概念。
- 易错差异：官方 `VpcConfig` 语法中没有 `InternetAccess` 字段，把它写进 `VpcConfig` 不符合官方 Schema。要求关闭公网出站时在顶层显式写 `"InternetAccess": false`。
- 接入 VPC 后的 ENI 管理授权、交换机剩余可用地址需在目标账号核实；关闭公网出站且配置 VPC 后，函数访问公网云服务需经 VPC 内代理或私网端点，这类网络可达性由部署方验证。

### 常用可选规格（仅在用户要求时写入）

- `Properties.Cpu`（Number）：单位 vCPU，为 0.05 的倍数，0.05~16；CPU 与内存（按 GB 计算）比例须在 1:1 到 1:4 之间。
- `Properties.MemorySize`（Integer）：单位 MB，为 64 的倍数，128 MB~32 GB。
- `Properties.DiskSize`（Integer）：单位 MB，仅可选 512 或 10240。
- `Properties.Timeout`（Integer）：单位秒，1~86400，默认 3；超时后函数被终止执行。
- `Properties.InstanceConcurrency`（Integer）：单实例可同时处理的请求数（单实例最大并发度），约束列未列数值范围；与函数级预留并发额度 `ConcurrencyConfig` 不是同一概念。
- 其他可选能力（`EnvironmentVariables`、`Layers`、`NasConfig`、`OssMountConfig`、`TracingConfig`、`CustomRuntimeConfig`、`CustomDns`、`GpuConfig`、`InstanceLifecycleConfig`、`Tags` 等）的字段与启用条件见官方 Schema，按需求确认。

### 更新行为与可引用输出

更新行为（官方属性表）：`FunctionName`、`Handler`、`Runtime`、`InternetAccess`、`Role`、`Code`、`LogConfig`、`VpcConfig` 及规格类属性标注允许更新；`Tags`、`DisableOndemand` 等标注不允许更新；其余属性以官方类型页为准。

可引用输出（`Fn::GetAtt`）：`FunctionId`（系统生成的函数唯一 ID）、`FunctionName`（函数名）、`ARN`（函数的 ARN）。同栈其他资源需要函数名时，用 `Fn::GetAtt: [<函数资源逻辑ID>, FunctionName]`。

使用 OSS 代码包的资源片段（占位符，展示必填项、代码来源与顶层 `InternetAccess` 的位置）：

```json
{
  "Type": "ALIYUN::FC3::Function",
  "Properties": {
    "FunctionName": "<函数名>",
    "Runtime": "<运行时枚举值>",
    "Handler": "<执行入口>",
    "Code": {
      "OssBucketName": "<代码包 Bucket 名称>",
      "OssObjectName": "<代码包 Object 名称>"
    },
    "InternetAccess": false
  }
}
```

来源：[ALIYUN::FC3::Function](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-function)、[ALIYUN::RAM::Role](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ram-role)、[函数计算访问其他云服务的授权](https://help.aliyun.com/zh/functioncompute/grant-function-compute-permissions-to-access-other-alibaba-cloud-services)。

## ALIYUN::FC3::Trigger（触发器）

事件入口，独立于函数声明与更新。必填属性（官方属性表）：`FunctionName`、`TriggerType`、`TriggerName`、`TriggerConfig`。

- 易错点：触发器类型的属性名是 `TriggerType`，不是 `Type`；写成 `Type` 不符合该资源的官方 Schema。
- `FunctionName`（String，必填）：目标函数名。同栈新建函数用 `Fn::GetAtt` 读取 `ALIYUN::FC3::Function` 的 `FunctionName`；函数名来自参数或字面量时，需确保目标函数已存在。
- `TriggerName`（String，必填）：只能包含字母、数字、下划线（_）和短划线（-），不能以数字、短划线开头，长度 1~128。
- `TriggerConfig`（Map，必填）：与 `TriggerType` 配套（如 timer、http、oss 等），内部字段使用 FC API 字段的小驼峰形式，不是 ROS 属性的大驼峰命名，不得凭字段名推断 ROS 层级：
  - 定时触发器（`timer`）：`cronExpression`（String，时间间隔形式如 `@every 4m`，或 CRON 表达式如 `0 0 4 * * *`）、`enable`（Boolean，是否启用；JSON 中写 `true`/`false` 布尔字面量，不要写成带引号的字符串），可附加 `payload`（String）作为触发消息中传入的事件内容（字段定义见 TimerTriggerConfig 结构文档）。三个字段类型以 TimerTriggerConfig 官方结构为准。
  - HTTP 触发器（`http`）：常用 `authType`（鉴权方式）与 `methods`（允许的 HTTP 方法列表）；`disableURLInternet` 设为 `true` 时，访问默认公网 URL 返回 403。
- `Description`（String，可选）：触发器描述。
- `Qualifier`（String，可选）：触发器绑定的函数版本或别名，默认 `LATEST`。
- `InvocationRole`（String，可选）：事件源（如 OSS）调用函数所使用的角色，与函数自身的执行角色 `Function.Role` 各有用途；是否必填取决于触发器类型与事件源授权方式，定时触发器不需要，按对应触发器文档确认。
- `SourceArn`（String，可选）：事件源的 ARN，是否需要及 ARN 写法取决于触发器类型。例如 OSS 和 Tablestore 触发器需要关联事件源 ARN。

更新行为（官方属性表）：`FunctionName`、`TriggerType`、`TriggerName`、`SourceArn` 不允许更新；`TriggerConfig`、`Description`、`InvocationRole`、`Qualifier` 允许更新。

可引用输出（`Fn::GetAtt`）：`TriggerId`（触发器 ID）；HTTP 类触发器还可返回 `UrlInternet`（公网访问地址）与 `UrlIntranet`（内网访问地址）。定时触发器常用 `TriggerId`。官方返回列表还包含 `FunctionName`、`TriggerName`。

最短局部示例（尖括号为占位符，逻辑 ID 与取值逐字按用户要求填写）：

```json
{
  "<触发器逻辑ID>": {
    "Type": "ALIYUN::FC3::Trigger",
    "Properties": {
      "FunctionName": {"Ref": "<函数名参数>"},
      "TriggerName": {"Ref": "<触发器名参数>"},
      "TriggerType": "timer",
      "TriggerConfig": {
        "cronExpression": "<周期表达式>",
        "enable": true,
        "payload": "<字符串>"
      }
    }
  }
}
```

触发器只声明事件入口；实际调用权限、用户代码行为与可达性仍由部署方验证。

来源：[ALIYUN::FC3::Trigger](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-trigger)、[TimerTriggerConfig 结构](https://help.aliyun.com/zh/functioncompute/api-fc-2023-03-30-struct-timertriggerconfig)、[HTTPTriggerConfig 结构](https://help.aliyun.com/zh/functioncompute/api-fc-2023-03-30-struct-httptriggerconfig)、[CreateTriggerInput 结构](https://help.aliyun.com/zh/functioncompute/api-fc-2023-03-30-struct-createtriggerinput)。

## ALIYUN::FC3::AsyncInvokeConfig（异步调用配置）

为单个函数配置异步调用行为（异步任务模式、事件存活时间、重试、成功/失败目标），按 `FunctionName` 关联已有或同栈函数，不需要改动 Function 资源本身。官方属性均位于资源 `Properties` 顶层：没有名为 `AsyncConfig` 的包装对象，不要按 FC API 请求体结构嵌套；异步任务开关的属性名是 `AsyncTask`（Boolean），不要写成 `StatefulInvocation`。

仅 `FunctionName`（String）必填；可选 `AsyncTask`（Boolean）、`MaxAsyncEventAgeInSeconds`（Integer，范围 1~604800 秒）、`MaxAsyncRetryAttempts`（Integer）、`DestinationConfig`（Map，含 `OnSuccess`/`OnFailure`，各含条件必填的 `Destination` String）。官方属性表将全部属性标注为不允许更新；`Fn::GetAtt` 返回值为无，不能对本资源写 `Fn::GetAtt` 输出，需要函数标识时对 Function 资源或传入参数引用。

字段约束、默认值来源、最小使用场景与校验要点见[异步调用配置细节页](knowledge://clouds/aliyun/products/fc3/asyncinvokeconfig.md)。

来源：[ALIYUN::FC3::AsyncInvokeConfig](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-asyncinvokeconfig)。

## ALIYUN::FC3::ConcurrencyConfig（并发配置）

为单个函数预留账号并发度，保障核心函数的并发额度，按 `FunctionName` 关联已有或同栈函数。预留并发占用账号并发的一部分，其他函数不可使用这部分并发；预留并发包括预留实例和按量实例的总并发。`FunctionName`（String）与 `ReservedConcurrency`（Integer）均必填，官方属性表将两者标注为不允许更新。资源 Schema 未给出数值范围，账号可用并发配额需在目标账号核实。`Fn::GetAtt` 返回值为无。

易错差异：`ReservedConcurrency` 是函数级预留的账号并发额度，与 `ALIYUN::FC3::Function` 的 `InstanceConcurrency`（单个实例可同时处理的请求数）不是同一概念；预留实例的数量管理属于 `ALIYUN::FC3::ProvisionConfig`，也不要混用。

最小使用场景与校验要点见[并发配置细节页](knowledge://clouds/aliyun/products/fc3/concurrencyconfig.md)。

来源：[ALIYUN::FC3::ConcurrencyConfig](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-concurrencyconfig)。

## DATASOURCE::FC::Aliases（只读查询服务别名列表）

只读数据源，查询指定服务下已存在的别名，不创建、修改或删除别名，也不改动服务与函数。适用前提：服务已在目标账号和地域中存在（查询时无需声明 `ALIYUN::FC::Service` 或 `ALIYUN::FC::Function`），模板只需要别名名称列表用于输出或后续引用，服务名由调用方提供。类型命名空间是 `DATASOURCE::FC`（不是 `FC3`），输入按服务名定位，属旧版 FC 2.0 体系（与 `ALIYUN::FC::Service` 配套）；FC 3.0 没有 Service 层级，面向 FC3 函数级对象时另行核对对应数据源类型与属性，不要套用本类型字段。服务是否存在、调用方有无读取权限、返回内容是否非空属账号侧事实，模板生成与离线校验不能证明。下文离线核对清单中“资源类型名属于 `ALIYUN::FC3::*`”一条针对 FC3 业务管理模板；按用户要求生成的只读数据源查询模板使用用户指定的数据源类型，不受该条限制，但两套体系的属性结构仍不可混用。

输入属性（按官方属性摘要逐项核实，均位于资源 `Properties` 顶层）：

| 属性（Properties 下） | 类型 | 必须 | 约束 |
|---|---|---|---|
| `ServiceName` | String | 是 | 服务名称，定位要查询的已有服务；属性摘要未列长度或字符限制，需要精确边界时查目标官方类型页 |
| `Prefix` | String | 否 | 名称前缀过滤，返回的别名名称必须以 `Prefix` 开头（如 `Prefix` 为 `a` 时只返回以 `a` 开头的别名）；不需要过滤时不写 |
| `RefreshOptions` | String | 否 | 栈更新时该数据源的刷新策略，允许值仅 `Always`、`Never`；`Never` 是默认值，更新栈时不刷新数据源 |

- 属性摘要中没有函数名属性：不要按 FC3 的 `FunctionName` 习惯或 FC API/SDK 请求参数添加未列出的字段；摘要未覆盖的过滤维度使用前查该数据源官方类型页，无法确认时如实标注。
- 数据源资源同样必须显式写出 `Properties`。服务名由调用方提供时声明 `String` 参数并用 `Ref` 引用，不要为查询虚构服务或函数资源。
- 配套管理资源 `ALIYUN::FC::Service` 的官方属性表中 `ServiceName`（String）必填、长度 1~128，其 `Fn::GetAtt` 返回值包括 `ServiceId`、`ServiceName` 等；这些是 Service 管理资源的输入约束与输出，不是本数据源的输入约束或输出，本数据源 `ServiceName` 的精确边界仍以该数据源官方类型页为准。
- `ALIYUN::FC::Service` 的可用 `Fn::GetAtt` 输出属性完整列表（官方属性摘要核对）：`InternetAccess`、`LogProject`、`Logstore`、`Role`、`ServiceId`、`ServiceName`、`Tags`、`VpcId`。对 Service 资源写 `Fn::GetAtt` 时属性只能取自该列表，第一个元素必须是已声明的 Service 资源逻辑 ID，不能是参数名或伪参数；这些输出属于 Service 管理资源，不能当作 `DATASOURCE::FC::Aliases` 的返回值。只读查询别名的模板不声明 Service 资源，也就没有 Service 输出可引用；需要服务名本身时 `Ref` 传入的参数。
- `ALIYUN::FC::Service` 自身的常用可选输入（官方属性摘要核对，均位于 Service 资源 `Properties` 顶层，仅在用户要求时写入，不主动补齐）：`Description`（String，服务描述）；`InternetAccess`（Boolean，设为 true 开启公网访问）；`Role`（String，授予函数计算访问用户云资源（如向用户日志库推送日志）权限的角色）；`LogConfig`、`NasConfig`、`VpcConfig`、`OssMountConfig`、`TracingConfig`（均为 Map，分别为日志投递、NAS 挂载、VPC 网络（在指定 VPC 内创建 ENI）、OSS 挂载与链路追踪配置，子字段未在本页展开，需要时查 Service 官方类型页，不得凭 FC API/SDK 参数名推断层级）；`DeletionForce`（Boolean，官方默认 false；仅在指定 `VpcConfig` 时有意义，为 true 时删除服务不等待网络接口清理）；`Tags`（List，官方约束 `Length.Max = 20`，最多 20 项，每项含 `Key`（必填）与 `Value` 两个属性）；`VpcBindings`（List，官方约束 `Length.Max = 20`，最多 20 项，限定函数仅能通过指定 VPC 调用；默认未绑定时可通过公网与内网端点调用）。这些是 Service 管理资源的输入约束，不是本数据源的输入，也不得套用到 `ALIYUN::FC3::*` 资源上；FC3 模板中不声明 Service（见“资源边界与选型”）。

可引用输出（`Fn::GetAtt`）：`AliasNames`（别名名称列表）、`Aliases`（别名详情列表）。只需要名称时用 `AliasNames`；`Aliases` 列表项的内部字段未在属性摘要中展开，需要其中字段时先查官方类型页确认结构，不要凭 FC API 返回体推断。别名数量、顺序与是否存在由账号现状决定，不要在模板中硬编码索引或假定列表非空，输出为空列表不代表模板错误。

完整示例（只读查询，适用于服务与函数已存在、只需读取别名名称列表的场景）：参数 `PrimaryServiceName`（String）由调用方提供，不设 `Default`；资源逻辑 ID 为 `Primary`，`Properties.ServiceName` 通过 `{"Ref": "PrimaryServiceName"}` 引用该参数；输出 `PrimaryResult` 使用 `{"Fn::GetAtt": ["Primary", "AliasNames"]}` 返回别名名称列表。本例的逻辑 ID、参数名与输出名仅按本例要求逐字使用，不是其他场景的默认名称；仅使用指定的资源、属性与输出，可选的 `Prefix`、`RefreshOptions` 未主动补齐。示例只证明结构与引用正确，别名实际是否存在、列表是否非空需在目标账号核实：

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryServiceName": {
      "Type": "String"
    }
  },
  "Resources": {
    "Primary": {
      "Type": "DATASOURCE::FC::Aliases",
      "Properties": {
        "ServiceName": {
          "Ref": "PrimaryServiceName"
        }
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Value": {
        "Fn::GetAtt": [
          "Primary",
          "AliasNames"
        ]
      }
    }
  }
}
```

字段语义、查询与排错顺序、离线核对要点见[服务别名数据源细节页](knowledge://clouds/aliyun/products/fc3/datasource-fc-aliases.md)。

来源：[DATASOURCE::FC::Aliases](https://help.aliyun.com/zh/ros/developer-reference/datasource-fc-aliases#concept-2c05bf4)、[ALIYUN::FC::Service](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-service#concept-186414)。

## ALIYUN::FC::ProvisionConfig（旧版命名空间的预留配置）

`ALIYUN::FC::ProvisionConfig` 为旧版 FC 2.0 中已有服务下的已有函数创建预留实例配置，让固定数量的实例常驻以消除冷启动，预留数量由 `Target` 指定。它位于旧版 `ALIYUN::FC` 命名空间（与 `ALIYUN::FC::Service`、`ALIYUN::FC::Function` 同一套旧版类型体系），通过 `ServiceName` + `FunctionName` + `Qualifier` 三者定位目标。FC3 的 `ALIYUN::FC3::ProvisionConfig` 用 `FunctionName` 定位函数，可选用 `Qualifier` 指定函数别名——FC3 函数没有 Service 层级、不使用 `ServiceName` 定位。用户明确指定该类型时按该类型生成，不要因为“FC3 模板只用 `ALIYUN::FC3::*`”而改名或换类型。下文离线核对清单中“资源类型名属于 `ALIYUN::FC3::*`”一条针对 FC3 业务管理模板，按用户明确指定使用本类型不受该条限制（与旧版层、只读数据源的例外同理）。适用前提：`ServiceName`、`FunctionName`、`Qualifier` 指向的服务、函数与别名在部署时须真实存在于目标账号和地域——已存在时名称由调用方参数传入并用 `Ref` 引用，同栈新建时用对应已声明资源的合法引用；预留实例是否实际生效、配额与权限属账号侧事实，模板生成与离线校验不能证明。

输入属性（均位于资源 `Properties` 顶层且全部必填，按官方属性摘要逐项核对；本类型没有需要主动补齐的可选默认值）：

| 属性（Properties 下） | 类型 | 必须 | 约束 |
|---|---|---|---|
| `FunctionName` | String | 是 | 函数名，定位目标服务下的已有函数 |
| `Qualifier` | String | 是 | 预留配置作用的别名，官方描述为服务别名，例如官方模板中的 `TestFCAlias`。别名是否存在需在目标账号核实 |
| `ServiceName` | String | 是 | 服务名，官方约束 `Length.Min = 1`、`Length.Max = 128`（长度 1~128） |
| `Target` | Integer | 是 | 预留实例数量；官方摘要未列数值范围，账号可用预留配额需在目标账号核实；由参数传入时参数声明为 `Number` 并用 `Ref` 引用 |

其他可选属性未在离线官方摘要中覆盖：使用前查目标官方类型页确认字段名、类型与嵌套层级，不得凭 FC API/SDK 参数名推断 ROS 层级，也不要套用 `ALIYUN::FC3::ProvisionConfig` 的字段。

可引用输出（`Fn::GetAtt`，官方属性摘要核对的完整列表）：`FunctionName`、`Qualifier`、`Resource`、`ServiceName`、`Target`。第一个元素必须是已声明的本资源逻辑 ID，不能是参数名或伪参数；属性只能取自该列表。这些输出属于本资源，不得套用到 `ALIYUN::FC3::ProvisionConfig`、`ALIYUN::FC::Service` 或数据源上；`ServiceName` 是本资源的合法输出属性，可用于输出回填。`Resource` 的内部语义未在摘要中展开，需要时查官方类型页。

完整示例（适用于服务、函数与别名已存在，函数名、别名、服务名与预留数量全部由调用方提供，本栈只创建预留配置的场景）：资源逻辑 ID 为 `Primary`，类型 `ALIYUN::FC::ProvisionConfig`，显式写出 `Properties`；`FunctionName`、`Qualifier`、`ServiceName` 分别通过 `Ref` 引用 String 参数 `PrimaryFunctionName`、`PrimaryQualifier`、`PrimaryServiceName`，`Target` 通过 `Ref` 引用 Number 参数 `PrimaryTarget`；输出 `PrimaryResult` 使用 `{"Fn::GetAtt": ["Primary", "ServiceName"]}`。本例的逻辑 ID、参数名与输出名仅按本例要求逐字使用，不是其他场景的默认名称；实际任务中用户明确指定的逻辑 ID、参数名、输出名必须逐字保留，不得用本示例名称替代。仅使用指定的资源、属性与输出，未主动补齐可选属性，也未设 `Default`：

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryFunctionName": {
      "Type": "String"
    },
    "PrimaryQualifier": {
      "Type": "String"
    },
    "PrimaryServiceName": {
      "Type": "String"
    },
    "PrimaryTarget": {
      "Type": "Number"
    }
  },
  "Resources": {
    "Primary": {
      "Type": "ALIYUN::FC::ProvisionConfig",
      "Properties": {
        "FunctionName": {
          "Ref": "PrimaryFunctionName"
        },
        "Qualifier": {
          "Ref": "PrimaryQualifier"
        },
        "ServiceName": {
          "Ref": "PrimaryServiceName"
        },
        "Target": {
          "Ref": "PrimaryTarget"
        }
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Value": {
        "Fn::GetAtt": [
          "Primary",
          "ServiceName"
        ]
      }
    }
  }
}
```

输入与适用性说明：

- `PrimaryFunctionName`、`PrimaryQualifier`、`PrimaryServiceName`（String）：由调用方提供，`Ref` 后得到字符串写入 `Properties` 顶层对应属性；参数类型不替代资源属性约束，`ServiceName` 仍须满足长度 1~128，取值不合规仍会在部署时失败。
- `PrimaryTarget`（Number）：预留实例数量；资源属性 `Target` 为 Integer，调用方应传入整数值；数值范围官方摘要未列出，配额需在目标账号核实。
- 输出 `PrimaryResult` 取 `ServiceName`，该属性在本类型官方返回值列表内；第一个元素 `Primary` 是已声明的资源逻辑 ID，不是参数名。只需要传入的服务名本身时也可 `Ref` 入参，两者来源不同，按用户要求选择。
- 本例只证明结构与引用正确：服务、函数与别名是否存在、预留实例是否生效、权限与配额需在目标账号核实。

条件控制与输出引用最小片段（占位符，非完整模板；条件名、开关参数名、逻辑 ID、参数名、输出名与取值一律按用户要求逐字填写，本片段不是任何场景的默认命名）：按调用方开关决定是否创建预留配置时，资源与输出共用同一条件，通用规则见上文“条件控制与输出引用（最小片段）”。仅在用户要求条件控制时使用，不主动添加条件、环境分支或 `Default`：

```json
{
  "Parameters": {
    "<开关参数名>": {"Type": "String"},
    "<函数名参数>": {"Type": "String"},
    "<别名参数>": {"Type": "String"},
    "<服务名参数>": {"Type": "String"},
    "<预留数量参数>": {"Type": "Number"}
  },
  "Conditions": {
    "<条件名>": {"Fn::Equals": [{"Ref": "<开关参数名>"}, "<期望取值>"]}
  },
  "Resources": {
    "<预留配置逻辑ID>": {
      "Type": "ALIYUN::FC::ProvisionConfig",
      "Condition": "<条件名>",
      "Properties": {
        "FunctionName": {"Ref": "<函数名参数>"},
        "Qualifier": {"Ref": "<别名参数>"},
        "ServiceName": {"Ref": "<服务名参数>"},
        "Target": {"Ref": "<预留数量参数>"}
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Condition": "<条件名>",
      "Value": {"Fn::GetAtt": ["<预留配置逻辑ID>", "ServiceName"]}
    }
  }
}
```

片段核对要点：`Fn::Equals` 两个操作数的内容与顺序按用户要求逐字保留，本片段的操作数顺序不是默认顺序；用户要求为每个环境值各声明一个条件时，即使没有资源或输出引用，也逐项声明并核对。条件为假时预留配置不创建、该输出也不输出，因此不会出现 `Fn::GetAtt` 指向未创建资源；输出若要始终存在，去掉输出的 `Condition`，用 `Fn::If` 给出假值分支的替代值（见上文通用规则）。条件不放宽输入约束：条件为真而创建资源时，四个必填属性仍须齐全并满足上表约束，不得置为 `ALIYUN::NoValue`；条件不改变引用合法性，输出 `Fn::GetAtt` 仍只能取本资源官方返回值列表中的属性。

环境切换变体（占位符，非完整模板；仅在用户要求用必填字符串开关参数在若干固定环境值中选择、并为每个环境值各声明一个条件时使用）：环境值、条件名、逻辑 ID、参数名、输出名与 `Fn::Equals` 操作数顺序一律逐字按用户要求填写，本片段不给出任何场景的默认命名；用户未要求环境切换时不主动添加 `Conditions`、`AllowedValues` 或环境分支。通用规则见上文“条件控制与输出引用（最小片段）”：

```json
{
  "Parameters": {
    "<环境开关参数名>": {
      "Type": "String",
      "Required": true,
      "AllowedValues": ["<环境值1>", "<环境值2>"]
    },
    "<函数名参数>": {"Type": "String"},
    "<别名参数>": {"Type": "String"},
    "<服务名参数>": {"Type": "String"},
    "<预留数量参数>": {"Type": "Number"}
  },
  "Conditions": {
    "<环境1条件名>": {"Fn::Equals": [{"Ref": "<环境开关参数名>"}, "<环境值1>"]},
    "<环境2条件名>": {"Fn::Equals": [{"Ref": "<环境开关参数名>"}, "<环境值2>"]}
  },
  "Resources": {
    "<预留配置逻辑ID>": {
      "Type": "ALIYUN::FC::ProvisionConfig",
      "Condition": "<环境1条件名>",
      "Properties": {
        "FunctionName": {"Ref": "<函数名参数>"},
        "Qualifier": {"Ref": "<别名参数>"},
        "ServiceName": {"Ref": "<服务名参数>"},
        "Target": {"Ref": "<预留数量参数>"}
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Condition": "<环境1条件名>",
      "Value": {"Fn::GetAtt": ["<预留配置逻辑ID>", "ServiceName"]}
    }
  }
}
```

环境切换片段核对要点：

- `Required: true` 与 `AllowedValues` 都写在 `Parameters` 下环境开关参数自己的定义内；`AllowedValues` 按用户给出的取值与顺序逐项列出，不自行增删或重排，部署时传入列表外的值会被拒绝。它们是参数级输入约束，不替代上表的资源属性约束；用户未要求必填时不主动写 `Required: true`。
- 每个环境值在 `Conditions` 下各对应一个条件，条件名按用户要求命名且模板内唯一；即使某个条件没有被任何资源或输出引用，也逐项声明并核对，不能因“未用到”而省略。条件定义的最外层是 `Fn::Equals`，两个操作数的内容与顺序逐字按用户要求：本片段与上文片段都是 `Ref` 在前、环境字面量在后，主参考“条件控制与输出引用（最小片段）”的片段是字面量在前，两种顺序都合法，但用户指定顺序时不得参照任何片段自行调换。
- 预留配置资源与输出共用同一个环境条件：条件为假时资源不创建、该输出也不输出，`Fn::GetAtt` 不会指向未创建的资源。输出属性仍限于本类型官方返回值列表 `FunctionName`、`Qualifier`、`Resource`、`ServiceName`、`Target`，需要其他属性时替换属性名，条件与引用约束不变；输出若要始终渲染，去掉输出的 `Condition` 并用 `Fn::If` 给出假值分支的替代值（见上文通用规则）。
- 输入核对：环境开关参数与四个预留配置输入参数都已在 `Parameters` 下声明后才可被 `Ref` 引用，类型与上文完整示例一致（函数名、别名、服务名为 `String`，预留数量为 `Number`）；条件为真而创建资源时四个必填属性仍齐全并满足上表约束（`ServiceName` 长度 1~128、`Target` 为整数），不得置为 `ALIYUN::NoValue`。`Default`、`NoEcho` 与参数元数据只在用户要求时写入。
- 离线校验只能核对条件已定义、操作数顺序、引用合法性与属性约束，不能证明部署时选中哪个环境；服务、函数与别名是否存在、预留配额与权限仍需在目标账号核实。

来源：[ALIYUN::FC::ProvisionConfig](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-provisionconfig#concept-2487597)。

## ALIYUN::FC::Layer（旧版命名空间的层资源）

`ALIYUN::FC::Layer` 用于创建层，把公共依赖、自定义运行时或工具库打包后供函数复用。它位于 `ALIYUN::FC` 命名空间（与 `ALIYUN::FC::Service` 同一套旧版类型体系），属性结构与 `ALIYUN::FC3::*` 不可混用；用户明确指定该类型时按该类型生成，不要因为“FC3 模板只用 `ALIYUN::FC3::*`”而改名或换类型。层代码包由调用方准备，模板只引用其位置或内联内容；层能否被目标函数运行时正确加载属运行时事实，模板生成与离线校验不能证明。层资源独立声明，创建层不需要为其声明 Service。下文离线核对清单中“资源类型名属于 `ALIYUN::FC3::*`”一条针对 FC3 业务管理模板，按用户明确指定使用本类型不受该条限制（与只读数据源的例外同理）。

输入属性（均位于资源 `Properties` 顶层，按官方属性表核对）：

| 属性（Properties 下） | 类型 | 必须 | 约束 |
|---|---|---|---|
| `Code` | Map | 是 | 层代码包，嵌套字段见下 |
| `CompatibleRuntime` | List | 是 | 层支持的运行时环境列表，官方约束 `Length.Min = 1`（至少 1 项）；官方文档举例 `nodejs12`、`nodejs10`、`nodejs8`、`nodejs6`、`python3`，取值随产品演进，写入前以目标官方 Schema 和目标函数运行时为准 |
| `LayerName` | String | 是 | ROS CDK 校验长度 1~64 且匹配 `^[a-zA-Z][_a-zA-Z0-9-]+$`，实际需至少两个字符。以字母开头，后续为字母、数字、下划线（_）或短划线（-） |
| `Description` | String | 否 | 层描述；用户未要求时不写 |

`Code` 嵌套字段（完整路径在 `Properties.Code` 下，均为 String）：

- `Code.ZipFile`：代码 ZIP 包的 Base64 编码。
- `Code.OssBucketName` 与 `Code.OssObjectName`：存放代码 ZIP 包的 OSS Bucket 名称与 Object 名称，两者必须同时指定。
- 优先级与必填性：`ZipFile` 优先级高于 `OssBucketName`/`OssObjectName`，同时提供时 `Code` 取 `ZipFile`；三个子字段在官方属性表中各自标注为非必填，但 `Code` 本身必填，因此至少提供一种代码来源，且不要写入官方未列出的子字段。

可引用输出（`Fn::GetAtt`）：`Arn`（层的 ARN）、`LayerName`（层名称）、`Version`（层版本）。把层交给其他资源或输出时写 `{"Fn::GetAtt": ["<层资源逻辑ID>", "Arn"]}`，第一个元素必须是已声明的层资源逻辑 ID，不能是参数名或伪参数；需要名称或版本号时分别取 `LayerName`、`Version`，不要套用其他资源的返回值属性名。函数引用层时通常使用层的 `Arn`；绑定字段与格式属对应函数资源的定义，按该函数资源官方 Schema 核对，不要写到本资源上。旧版 `ALIYUN::FC::Layer` 与 FC3 函数之间的跨版本挂接兼容性未在本页核实，以目标官方 Schema 与产品文档为准，不要凭类型名推断。

完整示例（适用于层代码包、兼容运行时列表与层名称全部由调用方提供、本栈只创建层的场景）：资源逻辑 ID 为 `Primary`，类型 `ALIYUN::FC::Layer`，显式写出 `Properties`；`LayerName` 通过 `{"Ref": "PrimaryLayerName"}` 引用 `String` 参数，`Code` 通过 `{"Ref": "PrimaryCode"}` 引用 `Json` 参数，`CompatibleRuntime` 通过 `{"Ref": "PrimaryCompatibleRuntime"}` 引用 `Json` 参数，两个 `Json` 参数均设 `NoEcho: true`；输出 `PrimaryResult` 使用 `{"Fn::GetAtt": ["Primary", "Arn"]}`。本例的逻辑 ID、参数名与输出名仅按本例要求逐字使用，不是其他场景的默认名称；三个参数都不设 `Default`，取值由调用方提供，可选的 `Description` 未主动补齐：

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryCode": {
      "Type": "Json",
      "NoEcho": true
    },
    "PrimaryCompatibleRuntime": {
      "Type": "Json",
      "NoEcho": true
    },
    "PrimaryLayerName": {
      "Type": "String"
    }
  },
  "Resources": {
    "Primary": {
      "Type": "ALIYUN::FC::Layer",
      "Properties": {
        "LayerName": {
          "Ref": "PrimaryLayerName"
        },
        "CompatibleRuntime": {
          "Ref": "PrimaryCompatibleRuntime"
        },
        "Code": {
          "Ref": "PrimaryCode"
        }
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Value": {
        "Fn::GetAtt": [
          "Primary",
          "Arn"
        ]
      }
    }
  }
}
```

输入与适用性说明：

- `PrimaryCode`（`Json`）：调用方传入 `Code` 对象本身，例如 `{"OssBucketName": "...", "OssObjectName": "..."}` 或 `{"ZipFile": "..."}`；用 `Json` 参数整体传入可避免把代码来源写死在模板里。`Ref` 该参数即得到完整的 `Code` 映射，仍受上表子字段组合与优先级约束。
- `PrimaryCompatibleRuntime`（`Json`）：调用方传入运行时字符串列表（至少 1 项），`Ref` 后作为 `CompatibleRuntime` 的 List 值；列表内容需与目标函数运行时匹配。
- `PrimaryLayerName`（`String`）：层名称，需满足长度 1~64 与 `^[a-zA-Z][_a-zA-Z0-9-]+$`；参数类型不替代资源属性约束，取值不合规仍会在部署时失败。
- `NoEcho: true` 是参数定义内的可选属性，用于掩码参数值回显（官方参数属性表把它列为可选，常用于敏感信息）；它不改变参数类型与 `Ref` 引用方式，是否设置按用户要求，不主动为其他参数添加。
- 官方 Layer 示例同样把 `Code`、`CompatibleRuntime` 的入参声明为 `Json` 类型参数并用 `Ref` 引用；该示例中的 `AssociationProperty`、`AssociationPropertyMetadata`、`MinLength` 等属示例参数元数据，只在用户明确要求时写入。
- 本例只证明结构与引用正确：代码包是否可读、运行时是否兼容、层能否被函数加载需在目标账号核实。

字段核对顺序、条件控制与输出引用的配合方式、校验要点见[层资源细节页](knowledge://clouds/aliyun/products/fc3/fc-layer.md)。
按调用方开关决定是否创建层、并让输出随之生效的最小条件片段（`Conditions` 定义 + 资源与输出 `Condition`、可选属性用 `Fn::If` 与 `ALIYUN::NoValue`、输出取 `Arn`/`LayerName`/`Version`）见[层资源细节页“条件控制与输出引用”](knowledge://clouds/aliyun/products/fc3/fc-layer.md)；仅在用户要求条件控制时使用，不主动为模板添加条件或环境分支。
按必填环境开关参数（`Required: true` 与依序 `AllowedValues`）为每个环境值各声明一个 `Fn::Equals` 条件（未被资源或输出引用的条件也逐项声明）、层与输出共用对应条件的最小环境切换片段，见[层资源细节页“条件控制与输出引用”](knowledge://clouds/aliyun/products/fc3/fc-layer.md)；`Fn::Equals` 两个操作数的内容与顺序按用户要求逐字保留，仅在用户要求环境切换时使用。
把 `Fn::If` 用在资源属性值（可选 `Description` 不需要时写 `{"Ref": "ALIYUN::NoValue"}`）与输出 `Value`（层带 `Condition`、输出不带 `Condition` 而用 `Fn::If` 给出假值替代值，使输出始终渲染）的最小条件片段与逐项输入核对，见[层资源细节页“条件控制与输出引用”](knowledge://clouds/aliyun/products/fc3/fc-layer.md)；仅在用户要求条件控制时使用，不主动添加条件、`Fn::If` 或环境分支。

来源：[ALIYUN::FC::Layer](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-layer#concept-c972875)、[ROS CDK FC 层名称约束](https://www.npmjs.com/package/@alicloud/ros-cdk-fc/v/1.15.0)、[Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。

## ALIYUN::FC::Version（旧版命名空间的服务版本发布）

`ALIYUN::FC::Version` 为旧版 FC 2.0 中指定的服务发布版本，供后续按版本引用；版本归属的服务由 `ServiceName` 定位。它位于旧版 `ALIYUN::FC` 命名空间（与 `ALIYUN::FC::Service`、`ALIYUN::FC::Function` 同一套旧版类型体系），属性结构与 `ALIYUN::FC3::*` 不可混用；FC 3.0 没有 Service 层级，面向函数发布版本的类型是 `ALIYUN::FC3::FunctionVersion`，两者是服务级与函数级两套版本类型，字段不可混用、不要互相替代。用户明确指定该类型时按该类型生成，不要因为“FC3 模板只用 `ALIYUN::FC3::*`”而改名或换类型；下文离线核对清单中“资源类型名属于 `ALIYUN::FC3::*`”一条针对 FC3 业务管理模板，按用户明确指定使用本类型不受该条限制（与旧版层、旧版预留配置、只读数据源的例外同理）。适用前提：`ServiceName` 指向的服务在部署时须真实存在于目标账号和地域——已存在时服务名由调用方参数传入并用 `Ref` 引用，同栈新建时用已声明 `ALIYUN::FC::Service` 资源的合法引用（如 `Fn::GetAtt` 取其 `ServiceName` 输出）；服务是否存在、版本能否发布成功、库存与权限属账号侧事实，模板生成与离线校验不能证明。

输入属性（均位于资源 `Properties` 顶层，按官方属性摘要逐项核对）：

| 属性（Properties 下） | 类型 | 必须 | 约束 |
|---|---|---|---|
| `ServiceName` | String | 是 | 服务名，官方约束 `Length.Min = 1`、`Length.Max = 128`（长度 1~128）；指向旧版 FC 2.0 的已有服务 |
| `Description` | String | 否 | 版本描述，官方摘要未列长度或格式约束；仅在用户要求时写入，不主动补齐 |

其他部署模式的条件必选项未在离线官方摘要中覆盖：使用前查目标官方类型页确认字段名、类型与嵌套层级，不得凭 FC API/SDK 参数名推断 ROS 层级，也不要套用 `ALIYUN::FC3::FunctionVersion` 的字段。

可引用输出（`Fn::GetAtt`，官方属性摘要核对的完整列表）：`ServiceName`、`VersionId`。第一个元素必须是已声明的本资源逻辑 ID，不能是参数名或伪参数；属性只能取自该列表。`VersionId` 是发布出的版本标识，供输出或后续按版本引用；只需要传入的服务名本身时也可 `Ref` 入参，两者来源不同，按用户要求选择。这些输出属于本资源，不得套用到 `ALIYUN::FC::Service`（其返回值完整列表见“DATASOURCE::FC::Aliases”章节）、`ALIYUN::FC3::FunctionVersion` 或数据源上。

完整示例（适用于服务已存在、服务名由调用方提供、本栈只发布服务版本的场景）：资源逻辑 ID 为 `Primary`，类型 `ALIYUN::FC::Version`，显式写出 `Properties`；`ServiceName` 通过 `{"Ref": "PrimaryServiceName"}` 引用 String 参数 `PrimaryServiceName`，该参数不设 `Default`，取值由调用方提供；输出 `PrimaryResult` 使用 `{"Fn::GetAtt": ["Primary", "VersionId"]}`。本例的逻辑 ID、参数名与输出名仅按本例要求逐字使用，不是其他场景的默认名称；实际任务中用户明确指定的逻辑 ID、参数名、输出名必须逐字保留，不得用本示例名称替代。仅使用指定的资源、属性与输出，可选的 `Description` 未主动补齐：

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "PrimaryServiceName": {
      "Type": "String"
    }
  },
  "Resources": {
    "Primary": {
      "Type": "ALIYUN::FC::Version",
      "Properties": {
        "ServiceName": {
          "Ref": "PrimaryServiceName"
        }
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Value": {
        "Fn::GetAtt": [
          "Primary",
          "VersionId"
        ]
      }
    }
  }
}
```

输入与适用性说明：

- `PrimaryServiceName`（String）：由调用方提供，不设 `Default`；`Ref` 后得到字符串写入 `Properties.ServiceName`。参数类型不替代资源属性约束，取值仍须满足长度 1~128，且指向的服务须已存在，不合规会在部署时失败。
- 输出 `PrimaryResult` 取 `VersionId`，该属性在本类型官方返回值列表内；第一个元素 `Primary` 是已声明的资源逻辑 ID，不是参数名。
- 本例只证明结构与引用正确：服务是否存在、版本是否发布成功需在目标账号核实。

最小条件控制与输出引用片段（占位符，非完整模板；仅在用户要求条件控制时使用，不主动添加条件、环境分支或 `Default`）：由调用方开关参数决定是否发布版本，资源与输出共用同一条件，输出取 `VersionId`。条件定义、`Fn::If` 与 `ALIYUN::NoValue` 的通用规则见上文“条件控制与输出引用（最小片段）”；条件名、开关参数名、逻辑 ID、参数名、输出名与取值一律按用户要求逐字填写，本片段不是任何场景的默认命名：

```json
{
  "Parameters": {
    "<开关参数名>": {"Type": "String"},
    "<服务名参数名>": {"Type": "String"}
  },
  "Conditions": {
    "<条件名>": {"Fn::Equals": ["<期望取值>", {"Ref": "<开关参数名>"}]}
  },
  "Resources": {
    "<版本资源逻辑ID>": {
      "Type": "ALIYUN::FC::Version",
      "Condition": "<条件名>",
      "Properties": {
        "ServiceName": {"Ref": "<服务名参数名>"}
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Condition": "<条件名>",
      "Value": {"Fn::GetAtt": ["<版本资源逻辑ID>", "VersionId"]}
    }
  }
}
```

片段核对要点：`Fn::Equals` 两个操作数的内容与顺序在用户指定时逐字保留，本片段的操作数顺序不是默认顺序。上例中输出与资源使用同一个条件，条件为假时版本资源不创建、该输出也不输出，因此不会出现 `Fn::GetAtt` 指向未创建资源；若希望输出始终渲染，去掉输出的 `Condition`，把 `Value` 改为 `{"Fn::If": ["<条件名>", {"Fn::GetAtt": ["<版本资源逻辑ID>", "VersionId"]}, "<条件为假时的替代值>"]}`，替代值只能来自参数、字面量或其他已声明资源的合法引用。用户要求按条件写入可选 `Description` 时，把 `Fn::If` 用在该属性值处，不需要时对应分支写 `{"Ref": "ALIYUN::NoValue"}`；必填的 `ServiceName` 仍须齐全，不得置为 `ALIYUN::NoValue`。条件不放宽输入约束：条件为真而创建资源时 `ServiceName` 仍须满足长度 1~128；条件不改变引用合法性，输出 `Fn::GetAtt` 仍只能取本资源官方返回值列表 `ServiceName`、`VersionId` 中的属性，开关参数与服务名参数都须先在 `Parameters` 下声明后才可被 `Ref` 引用。离线校验只能核对条件表达式结构与引用，不能证明部署时走哪个分支。

环境切换变体（占位符，非完整模板；仅在用户要求环境切换并为每个环境值声明条件时使用，不主动添加条件、环境分支或 `Default`）：由调用方必填字符串参数在固定环境值中选择环境，每个环境值在 `Conditions` 下各声明一个条件（包括未被任何资源或输出引用的条件），版本资源与输出共用所选环境对应的条件，输出取 `VersionId`。环境值、条件名、逻辑 ID、参数名、输出名与 `Fn::Equals` 两个操作数的顺序一律逐字按用户要求填写，本片段不给出任何场景的默认命名：

```json
{
  "Parameters": {
    "<环境开关参数名>": {
      "Type": "String",
      "Required": true,
      "AllowedValues": ["<环境值1>", "<环境值2>"]
    },
    "<服务名参数名>": {"Type": "String"}
  },
  "Conditions": {
    "<环境1条件名>": {"Fn::Equals": [{"Ref": "<环境开关参数名>"}, "<环境值1>"]},
    "<环境2条件名>": {"Fn::Equals": [{"Ref": "<环境开关参数名>"}, "<环境值2>"]}
  },
  "Resources": {
    "<版本资源逻辑ID>": {
      "Type": "ALIYUN::FC::Version",
      "Condition": "<环境1条件名>",
      "Properties": {
        "ServiceName": {"Ref": "<服务名参数名>"}
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Condition": "<环境1条件名>",
      "Value": {"Fn::GetAtt": ["<版本资源逻辑ID>", "VersionId"]}
    }
  }
}
```

环境切换片段核对要点：

- `Required: true` 与 `AllowedValues` 都写在 `Parameters` 下环境开关参数自己的定义内；`AllowedValues` 按用户给出的取值与顺序逐项列出，不自行增删或重排，部署时传入列表外的值会被拒绝；用户未要求必填时不主动写 `Required: true`。
- 每个环境值对应 `Conditions` 下一个条件，条件名按用户要求命名；即使某个条件没有被任何资源或输出引用（如本片段中的 `<环境2条件名>`），也逐项声明并核对，不能因“未用到”而省略。
- 本片段展示 `Fn::Equals` 先 `{"Ref": "<环境开关参数名>"}` 后环境字面量的写法，与上文先字面量后 `Ref` 的片段同为合法形式：相等判断不受操作数先后影响，但用户指定顺序时只能按用户顺序写，不要参照任何片段自行调换。
- 版本资源与输出共用同一个环境条件：条件为假时版本不创建、该输出也不输出，`Fn::GetAtt` 不会指向未创建资源；输出属性仍限于本类型官方返回值列表 `ServiceName`、`VersionId`，需要服务名时替换属性名，条件约束不变。
- 条件不放宽输入约束：条件为真而创建资源时，`ServiceName` 仍须满足长度 1~128 且指向已存在的旧版服务；必填的 `ServiceName` 不得置为 `ALIYUN::NoValue`；开关参数与服务名参数都须先在 `Parameters` 下声明后才可被 `Ref` 引用。离线校验只能核对条件表达式结构与引用，不能证明部署时走哪个分支。

多分支并存的最小片段（占位符，非完整模板；仅在用户要求为每个环境值各发布一个版本时使用，不主动添加条件、环境分支或 `Default`）：每个环境值各声明一个条件、一个 `ALIYUN::FC::Version` 资源和一个输出，资源与输出成对使用同一个条件，输出取 `VersionId`。环境值、条件名、逻辑 ID、参数名、输出名与 `Fn::Equals` 两个操作数的顺序一律逐字按用户要求填写，本片段不给出任何场景的默认命名：

```json
{
  "Parameters": {
    "<环境开关参数名>": {
      "Type": "String",
      "Required": true,
      "AllowedValues": ["<环境值1>", "<环境值2>"]
    },
    "<环境1服务名参数名>": {"Type": "String"},
    "<环境2服务名参数名>": {"Type": "String"}
  },
  "Conditions": {
    "<环境1条件名>": {"Fn::Equals": [{"Ref": "<环境开关参数名>"}, "<环境值1>"]},
    "<环境2条件名>": {"Fn::Equals": [{"Ref": "<环境开关参数名>"}, "<环境值2>"]}
  },
  "Resources": {
    "<环境1版本资源逻辑ID>": {
      "Type": "ALIYUN::FC::Version",
      "Condition": "<环境1条件名>",
      "Properties": {
        "ServiceName": {"Ref": "<环境1服务名参数名>"}
      }
    },
    "<环境2版本资源逻辑ID>": {
      "Type": "ALIYUN::FC::Version",
      "Condition": "<环境2条件名>",
      "Properties": {
        "ServiceName": {"Ref": "<环境2服务名参数名>"}
      }
    }
  },
  "Outputs": {
    "<环境1输出名>": {
      "Condition": "<环境1条件名>",
      "Value": {"Fn::GetAtt": ["<环境1版本资源逻辑ID>", "VersionId"]}
    },
    "<环境2输出名>": {
      "Condition": "<环境2条件名>",
      "Value": {"Fn::GetAtt": ["<环境2版本资源逻辑ID>", "VersionId"]}
    }
  }
}
```

多分支片段核对要点：

- 输出与资源按条件成对：每个输出的 `Fn::GetAtt` 第一个元素只能是与其 `Condition` 相同的那个版本资源逻辑 ID，不得指向带另一条件的资源，否则该条件为假时会引用未创建的资源。需要服务名时把 `VersionId` 换成 `ServiceName`，属性仍限于本类型官方返回值列表 `ServiceName`、`VersionId`。
- 每个版本资源都显式写出 `Properties` 并各自提供必填 `ServiceName`；两个服务名参数都须先在 `Parameters` 下声明后才可被 `Ref` 引用，取值仍须满足长度 1~128 且指向已存在的旧版服务。未被选中环境的资源不创建，但其参数仍按用户要求声明，不因分支未选中而省略声明或改写参数名；`NoEcho`、`Default` 与参数元数据只在用户要求时写入。
- 条件之间相互独立：每个 `Fn::Equals` 各自比较开关参数与一个环境字面量，同一时刻至多一个环境条件为真，是 `AllowedValues` 把开关参数限制为单个取值带来的结果，不是 `Conditions` 自带互斥机制；不要据此省略任一条件、合并条件或自行增删环境值。
- 用户只要求一个版本资源、只让它的 `ServiceName` 随环境切换时，不给资源与输出加 `Condition`，把 `Fn::If` 用在该必填属性值处，两个分支都写合法引用（如 `{"Ref": "<环境1服务名参数名>"}` 与 `{"Ref": "<环境2服务名参数名>"}`），任一分支都不得写成 `{"Ref": "ALIYUN::NoValue"}`；此时资源始终创建，输出可直接 `Fn::GetAtt` 取 `VersionId`，不需要假值替代值。
- 本片段与上文“资源与输出共用同一条件”“环境切换变体”“条件属性与常显输出”是可选写法，按用户要求选择其一，不叠加使用；用户未要求多分支时不主动把单资源扩成多资源。离线校验只能核对条件已定义、资源与输出条件配对、`Ref` 与 `Fn::GetAtt` 目标合法、必填属性齐全，不能证明部署时选中哪个环境，也不能证明服务存在或版本发布成功。
- 需要交付完整模板时，把所选片段落到上文完整示例的同一骨架上（`ROSTemplateFormatVersion`、`Parameters`、`Conditions`、`Resources`、`Outputs`），只声明用户指定的资源、属性与输出，逻辑 ID、参数名、条件名、输出名与取值逐字沿用用户要求，不主动补齐可选 `Description`、未被引用的资源或 `Default`。本资源的完整示例只给出上文一个，其余条件写法均以占位符片段表示：片段中的名称不是任何场景的默认命名，也不要把片段结构当作必须叠加的固定套路。

条件属性与常显输出的最小片段（占位符，非完整模板）：用户要求“版本按开关决定是否发布、可选 `Description` 按另一个开关决定是否写入、而输出始终渲染”时，把 `Fn::If` 分别放在资源属性值与输出 `Value` 处，按下例结构填写。本片段与上文“资源与输出共用同一条件”的片段是两种可选写法，按用户要求选择，不是叠加使用；条件名、开关参数名、逻辑 ID、参数名、输出名与取值一律逐字按用户要求填写，本片段不给出任何场景的默认命名。仅在用户要求条件控制时使用，不主动添加条件、`Fn::If`、环境分支或 `Default`：

```json
{
  "Parameters": {
    "<是否发布版本的开关参数名>": {"Type": "String"},
    "<是否写描述的开关参数名>": {"Type": "String"},
    "<服务名参数名>": {"Type": "String"},
    "<版本描述参数名>": {"Type": "String"},
    "<输出替代值参数名>": {"Type": "String"}
  },
  "Conditions": {
    "<是否发布版本的条件名>": {"Fn::Equals": ["<期望取值1>", {"Ref": "<是否发布版本的开关参数名>"}]},
    "<是否写描述的条件名>": {"Fn::Equals": ["<期望取值2>", {"Ref": "<是否写描述的开关参数名>"}]}
  },
  "Resources": {
    "<版本资源逻辑ID>": {
      "Type": "ALIYUN::FC::Version",
      "Condition": "<是否发布版本的条件名>",
      "Properties": {
        "ServiceName": {"Ref": "<服务名参数名>"},
        "Description": {"Fn::If": ["<是否写描述的条件名>", {"Ref": "<版本描述参数名>"}, {"Ref": "ALIYUN::NoValue"}]}
      }
    }
  },
  "Outputs": {
    "<输出名>": {
      "Value": {"Fn::If": ["<是否发布版本的条件名>", {"Fn::GetAtt": ["<版本资源逻辑ID>", "VersionId"]}, {"Ref": "<输出替代值参数名>"}]}
    }
  }
}
```

片段输入核对（通用条件规则见上文“条件控制与输出引用（最小片段）”，此处只列本片段逐项核对项）：

- 两个条件都在模板顶层 `Conditions` 下声明，条件名唯一，定义的最外层函数都是 `Fn::Equals`，操作数内容与顺序按用户要求逐字保留。`<是否写描述的条件名>` 只被属性值处的 `Fn::If` 引用，没有任何资源或输出的 `Condition` 指向它，仍必须声明：`Fn::If` 的第一个元素只能是已定义的条件名。
- 资源带 `Condition`、输出不带 `Condition` 而用 `Fn::If`：发布条件为假时版本资源不创建，输出仍渲染假值分支的替代值，因此不会让 `Fn::GetAtt` 指向未创建的资源。替代值只能来自已声明参数、字面量或其他已声明资源的合法引用；假值分支里不得写指向该带条件版本资源的 `Fn::GetAtt`。若不需要输出常显，改回上文输出与资源共用同一 `Condition` 的写法。
- `Fn::If` 三个元素依次为条件名、真值、假值。本例用它设置资源属性或输出值。ROS 允许在 `Conditions` 内嵌套 `Fn::If`，条件的最外层仍须用 `Fn::Equals`、`Fn::And`、`Fn::Or` 或 `Fn::Not`。可选 `Description` 在不需要的分支用 `{"Ref": "ALIYUN::NoValue"}` 删除该属性；必填的 `ServiceName` 不能置为 `ALIYUN::NoValue`，否则资源缺少必填输入。`ALIYUN::NoValue` 是伪参数，只能以 `Ref` 形式用于属性值处，不能作为 `Fn::GetAtt` 的被取属性资源。
- 输入核对：两个开关参数、服务名参数、版本描述参数与输出替代值参数均为 `String`，全部在 `Parameters` 下声明后才可被 `Ref` 引用；参数类型不替代资源属性约束，发布条件为真而创建资源时 `ServiceName` 仍须满足长度 1~128，且指向的服务须已存在于目标账号和地域。`NoEcho`、`Default`、`Required`、`AllowedValues` 与参数元数据只在用户要求时写入。
- 离线校验只能核对条件名已定义、`Fn::If` 元素顺序、`Ref` 与 `Fn::GetAtt` 目标合法、输出属性在本资源官方返回值列表 `ServiceName`、`VersionId` 之内，不能证明部署时走哪个分支。`ALIYUN::NoValue` 用在输出 `Value` 处的行为本页未核实，需要时查官方 Conditions 与 `Fn::If` 文档确认后再用，不要凭推断书写。

来源：[ALIYUN::FC::Version](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-version#concept-2454758)。

## 最小使用场景：异步调用配置与并发配置

场景：为一个函数（名称由参数传入，或引用同栈函数）设置异步调用失败重试与失败目的地，并预留并发度。两个配置资源相互独立，按需只声明其中之一。以下为最短局部示例，尖括号为占位符，逻辑 ID 与取值以用户要求为准：

```yaml
Resources:
  <异步配置逻辑ID>:
    Type: ALIYUN::FC3::AsyncInvokeConfig
    Properties:
      FunctionName: {Ref: <函数名参数>}
      MaxAsyncRetryAttempts: <整数重试次数>
      DestinationConfig:
        OnFailure:
          Destination: <失败目的地资源描述符>
  <并发配置逻辑ID>:
    Type: ALIYUN::FC3::ConcurrencyConfig
    Properties:
      FunctionName: {Ref: <函数名参数>}
      ReservedConcurrency: <按账号并发配额核定的整数>
```

- 仅写入用户要求或必填的属性：上例中 `AsyncTask`、`MaxAsyncEventAgeInSeconds`、`OnSuccess` 均为可选，用户未要求时不主动补齐；不需要失败回调时删去 `DestinationConfig`。
- 两个资源都没有 `Fn::GetAtt` 返回属性；输出中需要函数名时使用 `Ref` 参数或对 Function 资源 `Fn::GetAtt` 取 `FunctionName`，需要触发器 ID 时对已声明的 `ALIYUN::FC3::Trigger` 资源 `Fn::GetAtt: [<触发器逻辑ID>, TriggerId]`。
- 同一函数的多个配置资源应使用一致的 `FunctionName` 引用，避免一处用参数、另一处误写其他函数名。

## 查询顺序与离线核对清单

查找与排错顺序（每层解决不同问题，不要跨层替代）：

1. 先读本页与对应细节页（[异步调用配置](knowledge://clouds/aliyun/products/fc3/asyncinvokeconfig.md)、[并发配置](knowledge://clouds/aliyun/products/fc3/concurrencyconfig.md)）：其中已核对的字段可直接使用，不需要联网重查。先确认函数是随栈新建还是已存在（新建则声明 `ALIYUN::FC3::Function` 并用 `Fn::GetAtt` 引用其输出；已存在则用参数传函数名，不要虚构 Function 资源），再按需求选资源类型。
2. 细节页缺失或读取失败时，改用公共 Wiki 中该资源类型的官方定义（见“官方来源”），不要凭记忆或字段名补齐；确实无页可读时如实说明未覆盖，不要中断已有字段的使用。
3. ROS 层级问题（属性属于 `Properties` 顶层还是 Map/List 子字段、必填性、类型、范围、允许更新、`Fn::GetAtt` 返回值）只以目标资源的官方 ROS 类型页为准；ROS 类型页未展开内部字段的配置对象（如 `TriggerConfig`）查 FC API 结构文档（如 TimerTriggerConfig）。API/SDK 文档不能用来推断 ROS 层级，两类文档各按自身覆盖范围分别查证，不得互相替代。
4. 用 API 文档工具查询 FC 3.0 接口时显式指定 API 版本 `2023-03-30`；未指定版本时工具可能报无可用 API 版本。
5. 先判断错误性质再决定是否重试：文档搜索域名解析失败、API 元数据 “temporarily unavailable” 属瞬时故障，按工具提示稍候重试同一调用一次；仍失败则如实报告瞬时故障，不要把接口当作不支持，也不要改用未经核实的替代结论。参数缺失、版本未指定、资源类型名或字段拼写错误、查询目标不存在属输入问题，重试同一调用无效，应修正输入后重查。权限、配额、账号内资源是否存在属账号侧前提，文档查询不能证明，交由部署方在目标账号核实。
6. 任务必需字段仍无法确认时，在交付中明确标注未确认，不要猜测取值或层级。

数据源类型的查询顺序与管理资源一致：先读本页与[服务别名数据源细节页](knowledge://clouds/aliyun/products/fc3/datasource-fc-aliases.md)中已核对的字段；未覆盖时查该数据源官方类型页（见“官方来源”），或用 API 元数据工具按完整类型名（如 `DATASOURCE::FC::Aliases`）查询资源定义。元数据 “temporarily unavailable”、域名解析失败按上文第 5 条稍候重试同一调用一次，仍失败则如实报告瞬时故障，不要据此断言类型不存在，也不要改用未核实字段；类型名拼写错误、缺少查询参数属输入问题，修正后重查。

旧版层资源（`ALIYUN::FC::Layer`）的查询顺序与管理资源一致：先读本页“ALIYUN::FC::Layer”章节与[层资源细节页](knowledge://clouds/aliyun/products/fc3/fc-layer.md)中已核对的字段；`Code` 子字段组合、`CompatibleRuntime` 取值、`LayerName` 正则与长度、返回值列表未覆盖或存在版本差异时，查该类型官方页，或用 API 元数据工具按完整类型名 `ALIYUN::FC::Layer` 查询资源定义。元数据 “temporarily unavailable”、域名解析失败按上文第 5 条稍候重试同一调用一次，仍失败则如实报告瞬时故障，不要据此断言类型不存在或改用未核实字段；类型名拼写错误、缺少查询参数属输入问题，修正后重查。FC3 命名空间的层版本类型 `ALIYUN::FC3::LayerVersion` 字段未在本页核对，需要时另查其官方类型页，不要套用 `ALIYUN::FC::Layer` 的字段。

旧版预留配置（`ALIYUN::FC::ProvisionConfig`）的查询顺序与管理资源一致：先读本页“ALIYUN::FC::ProvisionConfig”章节中已核对的字段；四个必填属性、返回值列表或其他可选能力未覆盖或存在版本差异时，查该类型官方页（见“官方来源”），或用 API 元数据工具按完整类型名 `ALIYUN::FC::ProvisionConfig` 查询资源定义。元数据 “temporarily unavailable”、域名解析失败按上文第 5 条稍候重试同一调用一次，仍失败则如实报告瞬时故障，不要据此断言类型不存在或改用未核实字段；类型名拼写错误、缺少查询参数属输入问题，修正后重查。不要套用 `ALIYUN::FC3::ProvisionConfig` 的字段。

旧版服务版本（`ALIYUN::FC::Version`）的查询顺序与管理资源一致：先读本页“ALIYUN::FC::Version”章节中已核对的字段；`ServiceName` 长度约束、`Description`、返回值列表或其他部署模式的条件必选项未覆盖或存在版本差异时，查该类型官方页（见“官方来源”），或用 API 元数据工具按完整类型名 `ALIYUN::FC::Version` 查询资源定义。元数据 “temporarily unavailable”、域名解析失败按上文第 5 条稍候重试同一调用一次，仍失败则如实报告瞬时故障，不要据此断言类型不存在或改用未核实字段；类型名拼写错误、缺少查询参数属输入问题，修正后重查。不要套用 `ALIYUN::FC3::FunctionVersion` 的字段。

生成后离线核对清单（修正后重读模板逐项复核再交付）：

- 资源类型名属于 `ALIYUN::FC3::*`，未混入 FC 2.0 类型；必填属性齐全（Function：`FunctionName`/`Runtime`/`Handler`，另按代码形态提供 `Code` 或 `CustomContainerConfig`，二者条件必填、二选一；Trigger：`FunctionName`/`TriggerName`/`TriggerType`/`TriggerConfig`；AsyncInvokeConfig：`FunctionName`；ConcurrencyConfig：`FunctionName`/`ReservedConcurrency`）。
- 只读查询场景使用 `DATASOURCE::*` 类型（如 `DATASOURCE::FC::Aliases`），不受上一条管理资源类型限制；核对该数据源必填输入 `ServiceName` 已提供、`Properties` 已显式写出，且未主动添加 `Prefix`、`RefreshOptions` 等可选属性。
- 用户明确指定旧版类型（如 `ALIYUN::FC::Layer`）时按用户指定的类型生成，上面“资源类型名属于 `ALIYUN::FC3::*`”一条针对 FC3 业务管理模板；两套体系的属性结构仍不可混用。
- `ALIYUN::FC::Layer`：必填 `Code`、`CompatibleRuntime`、`LayerName` 齐全且显式写在 `Properties` 下；`LayerName` 同时满足长度约束和 `^[a-zA-Z][_a-zA-Z0-9-]+$`，正则要求至少两个字符；`CompatibleRuntime` 为列表且至少 1 项；`Code` 至少提供 `ZipFile` 或成对的 `OssBucketName`+`OssObjectName`（同时提供时以 `ZipFile` 为准）；输出属性在 `Arn`、`LayerName`、`Version` 之内；未主动补齐 `Description` 等可选属性。
- `ALIYUN::FC::ProvisionConfig`（用户明确指定时）：必填 `FunctionName`、`Qualifier`、`ServiceName`、`Target` 齐全且显式写在 `Properties` 顶层；`ServiceName` 长度 1~128；`Target` 为整数（经 `Number` 参数 `Ref` 传入时核对传入值满足 Integer 约束，未写成字符串）；`Fn::GetAtt` 属性在 `FunctionName`、`Qualifier`、`Resource`、`ServiceName`、`Target` 之内；未混入 `ALIYUN::FC3::ProvisionConfig` 的字段，未主动添加未要求的可选属性或条件。
- `ALIYUN::FC::Version`（用户明确指定时）：必填 `ServiceName` 齐全且显式写在 `Properties` 顶层，长度 1~128（经参数 `Ref` 传入时核对传入值满足该约束）；`Fn::GetAtt` 属性在 `ServiceName`、`VersionId` 之内；未混入 `ALIYUN::FC3::FunctionVersion` 的字段，未主动补齐 `Description` 等可选属性或条件。
- 条件控制：条件名在 `Conditions` 下唯一，定义的最外层函数是 `Fn::Equals`/`Fn::And`/`Fn::Or`/`Fn::Not`；资源与输出的 `Condition` 指向已定义条件名；`Fn::If` 的三个元素依次为条件名、真值、假值；引用带条件资源的输出已带同一条件或给出 `Fn::If` 假值分支；用户指定的条件名与操作数顺序逐字保留。
- 条件与环境开关的输入核对：用户要求为每个环境值声明的条件都在 `Conditions` 下逐项声明，包括没有任何资源或输出引用的条件；环境开关参数的 `Required: true` 与 `AllowedValues` 位于 `Parameters` 下该参数自己的定义内，取值与顺序逐项与用户要求一致；条件表达式与属性值中 `Ref` 的参数均已声明，`Fn::Equals` 两个操作数的内容与顺序逐字保留；带 `Condition` 的资源其必填属性（如 `ALIYUN::FC::Layer` 的 `Code`、`CompatibleRuntime`、`LayerName`）仍齐全，未被置为 `ALIYUN::NoValue`。
- 多分支条件配对：用户要求为每个环境值各声明资源与输出时，每个输出只 `Fn::GetAtt` 引用与其 `Condition` 相同的资源，不跨条件引用；`Fn::If` 用在必填属性（如 `ALIYUN::FC::Version` 的 `ServiceName`）时两个分支都是合法取值，不得为 `ALIYUN::NoValue`；用户只要求一个资源时不主动扩成多分支。
- 数据源输出名在该类型官方返回值列表内（`DATASOURCE::FC::Aliases` 为 `AliasNames`、`Aliases`）；`Fn::GetAtt` 的第一个元素是已声明的数据源逻辑 ID，不是参数名或伪参数。
- 触发器类型写在 `TriggerType`；`TriggerConfig` 内部字段为小驼峰且与触发器类型配套。
- 嵌套层级与官方 Schema 一致：`InternetAccess` 在 Function `Properties` 顶层、`DestinationConfig.OnFailure.Destination` 等路径逐层核对；数值属性满足官方范围（如 `MaxAsyncEventAgeInSeconds` 1~604800）。
- `Ref` 目标均为已声明资源/参数/支持的伪参数；`Fn::GetAtt` 目标均为已声明资源且属性在该资源官方返回值列表内（AsyncInvokeConfig、ConcurrencyConfig 无返回属性，对它们写 `Fn::GetAtt` 属于模板错误）。
- 用户指定的逻辑 ID、参数名、输出名逐字保留；未主动添加可选默认值；用户明确要求显式写入的取值没有遗漏。
- 本页仅支撑模板生成与离线校验；库存、权限、配额、部署与运行时健康未经验证，需在目标账号另行确认。

## 官方来源

- [ALIYUN::FC3::Function](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-function)
- [ALIYUN::FC3::Trigger](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-trigger)
- [ALIYUN::FC3::AsyncInvokeConfig](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-asyncinvokeconfig)
- [ALIYUN::FC3::ConcurrencyConfig](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-concurrencyconfig)
- [ALIYUN::FC3::ProvisionConfig](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-provisionconfig)
- [ALIYUN::FC3::CustomDomain](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-customdomain)
- [ALIYUN::FC3::FunctionVersion](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-functionversion)
- [ALIYUN::FC3::FunctionInvoker](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-functioninvoker)
- [ALIYUN::FC3::VpcBinding](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-vpcbinding)
- [ALIYUN::RAM::Role](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ram-role)
- [旧版 ALIYUN::FC::Function（从属于服务）](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-function)
- [DATASOURCE::FC::Aliases（只读查询服务别名）](https://help.aliyun.com/zh/ros/developer-reference/datasource-fc-aliases#concept-2c05bf4)
- [ALIYUN::FC::Service（旧版服务）](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-service#concept-186414)
- [ALIYUN::FC::Version（旧版服务版本）](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-version#concept-2454758)
- [ALIYUN::FC::ProvisionConfig（旧版预留配置）](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-provisionconfig#concept-2487597)
- [ALIYUN::FC::Layer（层）](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-layer#concept-c972875)
- [ALIYUN::FC3::LayerVersion（FC3 层版本）](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-layerversion)
- [条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)
- [Fn::If](https://help.aliyun.com/zh/ros/user-guide/function-if)
- [Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)
- [FC3 资源索引（含 AssociationProperty）](https://help.aliyun.com/zh/ros/fc3-resources)
- [资源类型索引](https://help.aliyun.com/zh/ros/developer-reference/list-of-resource-types-by-service)
- [TimerTriggerConfig 结构](https://help.aliyun.com/zh/functioncompute/api-fc-2023-03-30-struct-timertriggerconfig)
- [HTTP 触发器概述](https://help.aliyun.com/zh/functioncompute/http-triggers-overview)
- [函数计算访问其他云服务的授权](https://help.aliyun.com/zh/functioncompute/grant-function-compute-permissions-to-access-other-alibaba-cloud-services)
- [FC 3.0 与 2.0 版本差异](https://help.aliyun.com/zh/functioncompute/feature-updates-in-function-compute-3)
- [ROS CDK FC3 参考（由 Schema 生成）](https://cdk.alibabacloud.com/java/ROS-CDK-fc3/Structs/AsyncInvokeConfigProps/)、[ConcurrencyConfig](https://cdk.alibabacloud.com/java/ROS-CDK-fc3/Constructs/ConcurrencyConfig/)
