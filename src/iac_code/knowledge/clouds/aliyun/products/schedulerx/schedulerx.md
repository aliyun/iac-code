# 分布式任务调度 SchedulerX ROS 资源参考

本页地址：`knowledge://clouds/aliyun/products/schedulerx/schedulerx.md`。

适用范围：编写或复核阿里云 ROS（资源编排服务）原生模板（JSON/YAML）中涉及 SchedulerX 的资源，覆盖 `ALIYUN::SchedulerX::Namespace` 与 `ALIYUN::SchedulerX::Job` 的资源关系、必填与条件约束、常用字段和校验要求；不适用于 Terraform 等其他 IaC 形态。本页仅覆盖模板生成与离线校验知识，不表示库存、权限、部署或运行时健康已验证。字段定义以官方资源文档与 ROS `GetResourceType` schema 为准；官方快照未覆盖、被截断或存在版本差异的字段，写入前查询目标官方 schema 确认，不臆造参数值或部署能力。来源见文末。

## 导航

- 资源关系与依赖
- ALIYUN::SchedulerX::Namespace 字段
- ALIYUN::SchedulerX::Job（必填属性、条件规则、常用可选属性）
- 典型场景：在已有应用分组中创建定时任务
- 通用模板编写约束（含 Ref / Fn::GetAtt 引用与命名规则）
- 易错点
- 校验与错误处理
- 官方来源

## 资源关系与依赖

- `ALIYUN::SchedulerX::Namespace` 可独立声明，仅 `Name` 必填；可用输出属性为 `NamespaceUid`。
- `ALIYUN::SchedulerX::Job` 必须归属一个命名空间和一个应用分组：`Properties.Namespace` 与 `Properties.GroupId` 均为必填 string；可用输出属性为 `JobId`。
- 需要同时创建时，顺序为命名空间、应用分组、任务。应用分组和任务可以通过 `Fn::GetAtt` 取命名空间的 `NamespaceUid`。若任务的 `GroupId` 与分组的同名属性从同一个参数传入，在任务上显式声明 `DependsOn` 指向应用分组。
- 命名空间由外部提供（不在本模板内创建）时，`Properties.Namespace` 可直接传命名空间标识字符串，或通过 `Ref` 引用已声明的 String 参数，取值由调用方提供。
- 对 Namespace 资源使用 `Ref` 的返回值语义、可选输入属性 `Uid` 与输出属性 `NamespaceUid` 的对应关系均未被离线快照覆盖；依赖 `Ref` 传递命名空间标识前，须核对官方资源文档或 `GetResourceType`，不得假设 `Ref` 返回 UID；确认前优先使用已文档化的 `Fn::GetAtt` 取 `NamespaceUid`。
- `GroupId` 使用与 `Namespace` 对应的现有应用 ID，可在 SchedulerX 应用管理页面查看。应用 ID 在同一命名空间内唯一。需要从零配置时，按官方 ROS 应用分组文档创建分组。

## ALIYUN::SchedulerX::Namespace 字段

以下均为该资源 `Properties`（完整路径 `Resources.<逻辑ID>.Properties`）下的属性：

| 属性 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `Name` | string | 是 | 命名空间名称 |
| `Description` | string | 否 | 命名空间描述 |
| `Uid` | string | 否 | 命名空间 UID，全局唯一；官方建议用 UUID 生成，用户未指定时不主动填写 |

输出属性（`Fn::GetAtt` 可取）：`NamespaceUid`，命名空间标识。注意 `Uid` 是可选输入属性，`NamespaceUid` 是输出属性，二者不可混用。

## ALIYUN::SchedulerX::Job 字段

### 必填属性

以下均为该资源 `Properties`（完整路径 `Resources.<逻辑ID>.Properties`）下的属性，六项全部必填：

| 属性 | 类型 | 允许值 / 说明 |
| --- | --- | --- |
| `ExecuteMode` | string | 枚举：`standalone`、`broadcast`、`parallel`、`batch`、`sharding` |
| `GroupId` | string | 任务所属应用分组 ID |
| `JobType` | string | 枚举：`python`、`xxljob`、`java`、`shell`、`golang`、`go`、`http`、`dataworks` |
| `Name` | string | 任务名称 |
| `Namespace` | string | 所属命名空间标识，传递方式见「资源关系与依赖」 |
| `TimeType` | integer | 枚举：`1`=cron、`3`=fixed_rate、`4`=second_delay、`5`=one_time、`100`=api、`-1`=none |

输出属性（`Fn::GetAtt` 可取）：`JobId`，任务 ID。

### 条件必填与配套规则

以下均为 `ALIYUN::SchedulerX::Job` 的 `Properties` 下属性，条件成立时必须写入对应条件必填项：

- `ClassName`（string）：`JobType=java` 时必填，值为任务接口的全限定类名。
- `TimeExpression` 为字符串。cron（`1`）填 cron 表达式，fixed_rate（`3`）填秒数，second_delay（`4`）填 1–60 秒，one_time（`5`）填 `yyyy-MM-dd HH:mm:ss` 或毫秒 Unix 时间戳，api（`100`）无需填写。
- `Content`（string）：`python`、`shell`、`k8s` 任务为脚本内容；`go` 任务的内容是包含 `jobName` 的 JSON 字符串，名称与已注册任务一致。
- `XAttrs`（map，路径 `Resources.<逻辑ID>.Properties.XAttrs`）：官方描述称 `k8s` 类任务必填；快照示例：job 任务 `{"resource":"job"}`，shell 任务 `{"image":"busybox","resource":"shell"}`（完整键集被截断）。注意 `k8s` 未出现在 `JobType` 允许值枚举中，属文档版本差异，使用前以当前官方 schema 为准，不得凭描述推断枚举。
- `NamespaceSource`（string）：仅特定第三方集成场景必填。
- `Calendar`（string，自定义日历）与 `DataOffset`（integer，时间偏移，单位秒）：仅适用于 cron 任务。
- 高级字段 `ConsumerSize`、`DispatcherSize`、`PageSize`、`QueueSize`、`TaskAttemptInterval`、`TaskMaxAttempt`：官方描述面向 `parallel` 与 `grid` 执行方式；`grid` 不在 `ExecuteMode` 枚举中，使用时核对官方 schema。

### 常用可选属性

仅在有用户要求或满足启用条件时写入，不主动补齐可选默认值。路径均为 `Resources.<逻辑ID>.Properties.<属性名>`：

| 属性 | 类型 | 默认值 / 范围 | 说明 |
| --- | --- | --- | --- |
| `AttemptInterval` | integer | 默认 30 | 任务失败重试间隔（秒） |
| `MaxAttempt` | integer | 默认 0 | 任务失败最大重试次数 |
| `MaxConcurrency` | integer | 默认 1，范围 1–200 | 最大并发实例数；已有实例仍在运行时不触发新实例 |
| `Timeout` | integer | 默认 7200 | 超时阈值（秒） |
| `TimeoutEnable` | boolean | — | 是否启用超时告警（true/false） |
| `TimeoutKillEnable` | boolean | — | 超时是否终止任务 |
| `FailEnable` | boolean | — | 是否启用失败告警 |
| `FailTimes` | integer | — | 触发告警的连续失败次数 |
| `MissWorkerEnable` | boolean | — | 无可用 worker 时是否告警 |
| `SuccessNoticeEnable` | boolean | — | 是否启用成功通知 |
| `SendChannel` | string | `default` 表示应用分组默认渠道 | 告警发送渠道，任务专用渠道可选 `sms`、`mail`、`phone` 或 `webhook` |
| `Priority` | integer | 枚举：`1`、`5`、`10`、`15` | 任务优先级：低 / 中 / 高 / 非常高 |
| `Parameters` | string | — | 任务参数 |
| `Timezone` | string | — | 任务时区 |
| `Description` | string | — | 任务描述 |
| `ConsumerSize` | integer | 默认 5 | 高级：parallel/grid 单机消费子任务的线程数 |
| `DispatcherSize` | integer | 默认 5 | 高级：parallel/grid 分发子任务的线程数 |
| `PageSize` | integer | 默认 100 | 高级：parallel/grid 每次拉取的子任务数 |
| `QueueSize` | integer | 默认 10000 | 高级：parallel/grid 子任务队列容量 |
| `TaskAttemptInterval` | integer | 默认 0 | 高级：parallel/grid 子任务失败重试间隔（秒） |
| `TaskMaxAttempt` | integer | 默认 0 | 高级：parallel/grid 子任务最大重试次数 |
| `ContactInfo` | list | 长度上限 10 | 官方已标记废弃（deprecated），新模板不要使用 |

嵌套结构说明：本页字段均直接位于资源 `Properties` 下（如 `ALIYUN::SchedulerX::Job` 的 `Properties.MaxConcurrency`）；`ContactInfo` 是 `Properties` 下的列表（列表项结构快照未给出，需要时查询官方 schema），`XAttrs` 是 `Properties` 下的 map。常用嵌套字段须写明所属资源与完整属性路径，区分 Properties、配置对象与列表项，不得凭字段名或 API/SDK 参数推断 ROS 层级。

## 典型场景：在已有应用分组中创建定时任务

在已存在的命名空间和应用分组中新建独立执行的 cron 任务。`NamespaceUid` 和 `GroupId` 由调用方提供，且必须指向同一命名空间内的应用。示例使用 Java 任务，`ClassName` 填已在应用 worker 注册的任务类。

```json
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Parameters": {
    "NamespaceUid": {
      "Type": "String"
    },
    "GroupId": {
      "Type": "String"
    },
    "JobName": {
      "Type": "String"
    },
    "CronExpression": {
      "Type": "String"
    },
    "JobClassName": {
      "Type": "String"
    }
  },
  "Resources": {
    "SchedulerxCronJob": {
      "Type": "ALIYUN::SchedulerX::Job",
      "Properties": {
        "Name": {
          "Ref": "JobName"
        },
        "Namespace": {
          "Ref": "NamespaceUid"
        },
        "GroupId": {
          "Ref": "GroupId"
        },
        "JobType": "java",
        "ExecuteMode": "standalone",
        "TimeType": 1,
        "TimeExpression": {
          "Ref": "CronExpression"
        },
        "ClassName": {
          "Ref": "JobClassName"
        }
      }
    }
  },
  "Outputs": {
    "JobIdOutput": {
      "Label": "任务 ID",
      "Value": {
        "Fn::GetAtt": [
          "SchedulerxCronJob",
          "JobId"
        ]
      }
    }
  }
}
```

- Outputs 所取属性名必须与资源输出定义一致：命名空间标识用 `NamespaceUid`，任务 ID 用 `JobId`，不得臆造属性名；输出项名称本身按用户指定或占位命名。
- 若选择其他受支持的任务类型，按对应规则提供任务内容。`TimeType=100` 的 API 触发任务可以省略 `TimeExpression`。
- 示例按必填项、枚举与引用合法性构造，API 可达时可提交 ROS `ValidateTemplate` 校验；离线结构校验通过不代表云端校验或部署已执行。

## 通用模板编写约束

- 用户明确指定的资源逻辑 ID、参数名与输出名必须逐字保留；`Ref` / `Fn::GetAtt` 必须使用这些 ID，不得自行改名、添加后缀或用示例名称替代。用户指定的命名及未授权改动的部分一律保留；本页示例中的名称仅为占位，不构成命名建议。
- `Ref` 的合法目标：已声明资源、已声明参数或支持的 ROS 伪参数（伪参数清单以 ROS 官方文档为准）。
- `Fn::GetAtt` 的合法目标：仅已声明资源的合法属性（如 `NamespaceUid`、`JobId`）；参数和伪参数不能作为被取属性的资源。两个运算符的合法目标集合不同，以上两条规则分别适用，不得混用或合并为同一组目标。
- 生成或修改业务模板时，仅补充用户要求、必填或条件必填的属性，不主动补齐可选默认值；可选能力按上文启用条件介绍和使用。用户明确指定的模式、版本或规格要显式写入对应 ROS 属性，即使等于服务默认值。用户明确要求声明的参数、条件、资源与输出须逐一全部落实；即使某个条件未被任何资源或输出引用，也须按要求声明，不得省略。
- `AssociationProperty`、`AssociationPropertyMetadata` 等参数元数据位于 `Parameters` 下对应参数的定义内，只按用户指定的字段和值填写。
- 条件部署是可选能力，并非 SchedulerX 资源的全局限制：需按环境等条件决定是否创建 Job 时，在模板顶层 `Conditions` 段用 `Fn::Equals` 定义条件，其值为两元素列表（如 `[{"Ref": "<模式参数名>"}, "<环境取值>"]`，第一个操作数引用已声明参数，第二个为对应取值）；选择环境的参数可用 `AllowedValues` 限定取值，顺序按用户给定排列。条件名、参数名、取值与资源逻辑 ID 均逐字使用用户指定值，不得改名或用示例替代。
- `Condition` 的层级须区分：资源级 `Condition` 位于 `Resources.<逻辑ID>` 下，与 `Type`、`Properties` 同级，不是 `Properties` 内的属性；输出级 `Condition` 位于 `Outputs.<输出名>` 下，与 `Value` 同级。通过 `Fn::GetAtt` 引用条件资源的输出项应使用同一 `Condition`，避免条件不成立时引用未创建的资源。`Conditions`/`Fn::Equals` 的完整语义以 ROS 官方文档为准。
- 资源类型约束只适用于本次涉及的资源，不据此删除模板中既有的非目标资源。
- 任务必需但未确认的字段，查询 ROS `GetResourceType` 或官方资源文档；无法确认时在交付说明中如实说明，不得臆造参数值或部署能力。

## 易错点

- `TimeType` 是 integer：cron 写 `1`，不能写字符串 `"cron"`；经参数传入时，参数 `Type` 用 `Number`，与 integer 属性匹配。
- `Uid`（可选输入属性）与 `NamespaceUid`（输出属性）是不同字段，不可混用。
- `JobType` 枚举同时含 `golang` 与 `go`，按用户指定值原样写入，不要自行归并。
- 快照枚举与描述不一致：`JobType` 枚举未列 `k8s`，但 `Content`/`XAttrs` 描述提及 k8s 任务；`ExecuteMode` 枚举未列 `grid`，但高级调优字段描述提及 parallel/grid。涉及此类取值时先查 `GetResourceType` 或官方资源文档确认当前枚举，不要直接采信任一侧。
- `ContactInfo` 已废弃，不要写入新模板。
- `MaxConcurrency` 默认 1：已有实例运行中时不触发新实例，这是产品语义而非模板错误。

## 校验与错误处理

- 离线最低校验：JSON/YAML 语法合法；属性名、必填项、枚举与范围逐项对照官方文档；`Ref`/`Fn::GetAtt` 目标存在性与属性合法性；Outputs 与资源输出定义一致（`NamespaceUid`、`JobId`）。
- 云端 API 可达时，用 ROS `ValidateTemplate` 校验模板；离线结构校验通过不等于在线 `ValidateTemplate` 通过，它也仅验证模板结构与属性合法性，不验证库存、权限、部署或运行时健康；在线校验不可用时如实说明。
- `GetResourceType` 元数据或文档搜索临时不可用（如元数据暂不可用、网络/DNS 解析失败）时：短暂等待后对同一调用原样重试一次；仍失败则如实报告临时故障，不得据此断言 API 或资源类型不受支持，不得跳过必要校验，也不得凭记忆补造字段。
- 本页未覆盖的字段、被截断的描述或版本差异：写入前查询目标官方资源文档或 `GetResourceType`；无法确认时明确说明。

## 官方来源

- `ALIYUN::SchedulerX::Namespace`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-namespace
- `ALIYUN::SchedulerX::Job`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job

资源字段来自上述官方文档与 `GetResourceType` schema。`XAttrs` 描述中的任务类型与允许的 `JobType` 枚举有差异，使用前核对目标 schema。
- [ROS 应用分组资源](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-appgroup)
- [SchedulerX 应用管理与应用 ID](https://help.aliyun.com/zh/schedulerx/schedulerx-serverless/user-guide/application-management)
