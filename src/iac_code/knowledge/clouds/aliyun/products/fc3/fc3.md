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

选型要点：

- 函数本体用 `Function`；定时或事件驱动调用函数用 `Trigger`；调整异步调用的重试与成功/失败回调行为用 `AsyncInvokeConfig`；限制/预留某函数的并发额度用 `ConcurrencyConfig`；消除冷启动的预留实例与弹性伸缩策略用 `ProvisionConfig`。
- `Trigger`、`AsyncInvokeConfig`、`ConcurrencyConfig` 都只通过 `FunctionName` 定位目标函数，不要求函数在同一栈内创建：面向已有函数时，函数名通常由参数传入并用 `Ref` 引用，不要虚构 Function 资源；面向同栈新建函数时，用 `Fn::GetAtt` 读取函数资源的 `FunctionName`。
- 触发器与配置资源只声明入口或策略；实际调用权限、用户代码行为与网络可达性由部署方在目标账号验证，模板生成与离线校验不能替代这些验证。
- 只需读取已有服务下的别名名称（服务与函数已存在、不在本栈创建）时用 `DATASOURCE::FC::Aliases`；不要为查询而声明服务或函数管理资源，也不要把管理资源的属性名当作数据源的返回值。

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
"<参数名>": {
  "Type": "String",
  "AssociationProperty": "<关联属性，如 ALIYUN::FC3::Function::FunctionName>"
}
```

## ALIYUN::FC3::Function（函数本体）

函数本体。必填属性（官方属性表）：

| 属性 | 类型 | 约束 |
|---|---|---|
| `FunctionName` | String | 只能包含字母、数字、下划线（_）和短划线（-），不能以数字、短划线开头，长度 1~64 |
| `Handler` | String | 函数执行入口，格式随运行时而定（如 `文件名.方法名`），需与代码包中的实际入口一致 |
| `Runtime` | String | 运行时环境，枚举见下 |

`Runtime` 官方 Schema 列出的取值包括：`nodejs8`、`nodejs10`、`nodejs12`、`nodejs14`、`nodejs16`、`nodejs18`、`nodejs20`、`go1`、`python2.7`、`python3`、`python3.9`、`python3.10`、`java8`、`java11`、`php7.2`、`dotnetcore2.1`、`dotnetcore3.1`、`custom`、`custom.debian10`、`custom-container`。该列表随产品演进，写入前以目标官方 Schema 为准。自定义运行时需配合 `CustomRuntimeConfig`（如 `Command`、`Args`、`Port`）；容器镜像形态使用 `custom-container` 类运行时。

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

最短局部示例（占位符，仅示意必填项与顶层 `InternetAccess` 位置）：

```json
{
  "Type": "ALIYUN::FC3::Function",
  "Properties": {
    "FunctionName": "<函数名>",
    "Runtime": "<运行时枚举值>",
    "Handler": "<执行入口>",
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
  - HTTP 触发器（`http`）：常用 `authType`（鉴权方式）与 `methods`（允许的 HTTP 方法列表）；`disableURLInternet` 可禁用公网访问地址。
- `Description`（String，可选）：触发器描述。
- `Qualifier`（String，可选）：触发器绑定的函数版本或别名，默认 `LATEST`。
- `InvocationRole`（String，可选）：事件源（如 OSS）调用函数所使用的角色，与函数自身的执行角色 `Function.Role` 各有用途；是否必填取决于触发器类型与事件源授权方式，定时触发器不需要，按对应触发器文档确认。
- `SourceArn`（String，可选）：事件源的 ARN，官方 Schema 标注仅事件总线（eventbridge）类触发器需要填写。

更新行为（官方属性表）：`FunctionName`、`TriggerType`、`TriggerName`、`SourceArn` 不允许更新；`TriggerConfig`、`Description`、`InvocationRole`、`Qualifier` 允许更新。

可引用输出（`Fn::GetAtt`）：`TriggerId`（触发器 ID）；HTTP 类触发器还可返回 `UrlInternet`（公网访问地址）与 `UrlIntranet`（内网访问地址）。定时触发器常用 `TriggerId`。其余属性未在官方返回值列表核实，使用前以该资源官方 Schema 的“返回值 Fn::GetAtt”列表为准。

最短局部示例（尖括号为占位符，逻辑 ID 与取值逐字按用户要求填写）：

```json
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
```

触发器只声明事件入口；实际调用权限、用户代码行为与可达性仍由部署方验证。

来源：[ALIYUN::FC3::Trigger](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-trigger)、[TimerTriggerConfig 结构](https://help.aliyun.com/zh/functioncompute/api-fc-2023-03-30-struct-timertriggerconfig)、[HTTP 触发器概述](https://help.aliyun.com/zh/functioncompute/http-triggers-overview)。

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

只读数据源，查询指定服务下已存在的别名，不创建、修改或删除别名，也不改动服务与函数。适用前提：服务与函数已在目标账号和地域中存在（不在本栈声明 `ALIYUN::FC::Service`、`ALIYUN::FC::Function`），模板只需要别名名称列表用于输出或后续引用，服务名由调用方提供。类型命名空间是 `DATASOURCE::FC`（不是 `FC3`），输入按服务名定位，属旧版 FC 2.0 体系（与 `ALIYUN::FC::Service` 配套）；FC 3.0 没有 Service 层级，面向 FC3 函数级对象时另行核对对应数据源类型与属性，不要套用本类型字段。服务是否存在、调用方有无读取权限、返回内容是否非空属账号侧事实，模板生成与离线校验不能证明。下文离线核对清单中“资源类型名属于 `ALIYUN::FC3::*`”一条针对 FC3 业务管理模板；按用户要求生成的只读数据源查询模板使用用户指定的数据源类型，不受该条限制，但两套体系的属性结构仍不可混用。

输入属性（按官方属性摘要逐项核实，均位于资源 `Properties` 顶层）：

| 属性（Properties 下） | 类型 | 必须 | 约束 |
|---|---|---|---|
| `ServiceName` | String | 是 | 服务名称，定位要查询的已有服务；属性摘要未列长度或字符限制，需要精确边界时查目标官方类型页 |
| `Prefix` | String | 否 | 名称前缀过滤，返回的别名名称必须以 `Prefix` 开头（如 `Prefix` 为 `a` 时只返回以 `a` 开头的别名）；不需要过滤时不写 |
| `RefreshOptions` | String | 否 | 栈更新时该数据源的刷新策略，允许值仅 `Always`、`Never`；`Never` 表示更新栈时不刷新数据源。默认值未在摘要中确认，用户未要求时不主动写入 |

- 属性摘要中没有函数名属性：不要按 FC3 的 `FunctionName` 习惯或 FC API/SDK 请求参数添加未列出的字段；摘要未覆盖的过滤维度使用前查该数据源官方类型页，无法确认时如实标注。
- 数据源资源同样必须显式写出 `Properties`。服务名由调用方提供时声明 `String` 参数并用 `Ref` 引用，不要为查询虚构服务或函数资源。
- 配套管理资源 `ALIYUN::FC::Service` 的官方属性表中 `ServiceName`（String）必填、长度 1~128，其 `Fn::GetAtt` 返回值包括 `ServiceId`、`ServiceName` 等；这些是 Service 管理资源的输入约束与输出，不是本数据源的输入约束或输出，本数据源 `ServiceName` 的精确边界仍以该数据源官方类型页为准。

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

生成后离线核对清单（修正后重读模板逐项复核再交付）：

- 资源类型名属于 `ALIYUN::FC3::*`，未混入 FC 2.0 类型；必填属性齐全（Function：`FunctionName`/`Runtime`/`Handler`，另按代码形态提供 `Code` 或 `CustomContainerConfig`，二者条件必填、二选一；Trigger：`FunctionName`/`TriggerName`/`TriggerType`/`TriggerConfig`；AsyncInvokeConfig：`FunctionName`；ConcurrencyConfig：`FunctionName`/`ReservedConcurrency`）。
- 只读查询场景使用 `DATASOURCE::*` 类型（如 `DATASOURCE::FC::Aliases`），不受上一条管理资源类型限制；核对该数据源必填输入 `ServiceName` 已提供、`Properties` 已显式写出，且未主动添加 `Prefix`、`RefreshOptions` 等可选属性。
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
- [FC3 资源索引（含 AssociationProperty）](https://help.aliyun.com/zh/ros/fc3-resources)
- [资源类型索引](https://help.aliyun.com/zh/ros/developer-reference/list-of-resource-types-by-service)
- [TimerTriggerConfig 结构](https://help.aliyun.com/zh/functioncompute/api-fc-2023-03-30-struct-timertriggerconfig)
- [HTTP 触发器概述](https://help.aliyun.com/zh/functioncompute/http-triggers-overview)
- [函数计算访问其他云服务的授权](https://help.aliyun.com/zh/functioncompute/grant-function-compute-permissions-to-access-other-alibaba-cloud-services)
- [FC 3.0 与 2.0 版本差异](https://help.aliyun.com/zh/functioncompute/feature-updates-in-function-compute-3)
- [ROS CDK FC3 参考（由 Schema 生成）](https://cdk.alibabacloud.com/java/ROS-CDK-fc3/Structs/AsyncInvokeConfigProps/)、[ConcurrencyConfig](https://cdk.alibabacloud.com/java/ROS-CDK-fc3/Constructs/ConcurrencyConfig/)
