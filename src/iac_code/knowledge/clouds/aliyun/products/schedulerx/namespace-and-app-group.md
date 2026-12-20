# 复用或创建 SchedulerX 命名空间与应用分组

本页在来源确定后核对 Namespace/AppGroup/Job 的字段、绑定、参数与输出，依据 [`ALIYUN::SchedulerX::Namespace`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-namespace)、[`ALIYUN::SchedulerX::AppGroup`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-appgroup)、[`ALIYUN::SchedulerX::Job`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job) 与[应用管理](https://help.aliyun.com/zh/schedulerx/schedulerx-serverless/user-guide/application-management)。入口见[SchedulerX 产品入口](knowledge://clouds/aliyun/products/schedulerx/schedulerx.md)，条件切换见[按环境复用或条件创建命名空间](knowledge://clouds/aliyun/products/schedulerx/namespace-environment-reuse.md)，既有模板改造见[命名空间配置迁移](knowledge://clouds/aliyun/products/schedulerx/namespace-migration.md)。

## 落地核对

- **复用已有**：只声明 `ALIYUN::SchedulerX::Job`，`Namespace` 与 `GroupId` 用 String 参数或调用方取值传入；二者必须同属一个命名空间，分组有可用 worker，所有者允许引用，不为形成依赖重复创建。
- **同栈创建**：先声明 `ALIYUN::SchedulerX::Namespace`，下游 `Namespace` 绑定用 `Fn::GetAtt` 取 `NamespaceUid`。
- **应用分组缺失**：Job 只消费 `GroupId`，不创建分组；可用控制台应用管理或 `ALIYUN::SchedulerX::AppGroup`。

## 字段与依赖

- `ALIYUN::SchedulerX::Namespace` 用于创建命名空间。`Name` 为 String、必填且不可更新；`Description` 为 String、可选且可更新；`Uid` 为 String、可选且不可更新，取值全局唯一，官方建议 UUID，调用方未指定时不自行生成。`Fn::GetAtt` 输出为 `NamespaceUid`。
- `ALIYUN::SchedulerX::AppGroup` 必填 `AppName`、`GroupId`、`Namespace`（均为 String），输出 `AppGroupId`。必填集合已按[官方属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-appgroup)核对完整：「必须」列仅这三项为「是」，其余属性均为「否」，未另标条件必填项；可选属性的取值与长度约束见下条，不据此推断条件必填。必填集合与输出属性名不必再联网抓同一页复核，来源不可达时直接采用本结论并附官方链接；属性表未给出的默认值、「繁忙」判定等仍属未知，不凭记忆补全。`GroupId` 是应用分组唯一标识，客户端初始化也使用该值。分组 `Namespace` 传命名空间标识，不是 `NamespaceName` 或逻辑资源 ID。同栈创建时分组 `Namespace` 取 `NamespaceUid`，任务 `GroupId` 可取 `AppGroupId`；若 Job 与分组共用参数而非资源引用，应显式 `DependsOn` 分组。
- **AppGroup 属性类型与参数映射（已核对[官方属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-appgroup)）**：`AppType`、`AppVersion`、`MaxJobs` 为 Integer，外部化用 `Number`，其中 `AppType`/`AppVersion` 官方取值 `1`、`2`；`EnableLog`、`ScheduleBusyWorkers` 为 Boolean，外部化用 `Boolean`；`MonitorConfig` 为 Map、`MonitorContacts` 为 List（官方长度上限 100），外部化用 `Json`；其余可选属性为 String。参数 `Type` 按资源定义匹配，不按取值外观判断。`ScheduleBusyWorkers` 的创建前取舍见[繁忙 worker 调度决策](knowledge://clouds/aliyun/products/schedulerx/app-group-busy-worker-scheduling.md)，逐属性「允许更新」分类、生效条件与复核边界见[应用分组配置约束与生效条件](knowledge://clouds/aliyun/products/schedulerx/app-group-configuration-constraints.md)。
- `ALIYUN::SchedulerX::Job` 的 `Namespace` 与 `GroupId` 必须指向同一命名空间内的有效对象；不匹配会导致归属错误或创建失败。
- Namespace 不在本栈创建时，`Namespace` 由参数或调用方取值传入，栈内依赖不能证明其存在。外部分组 ID 不是栈内资源名，不能作为 `Ref`、`Fn::GetAtt` 或 `DependsOn` 目标。

## 参数与输出

- 先按所选资源核对属性绑定与输入来源，确认没有误用另一资源的输入或业务开关；再核对 `Ref`、`Fn::GetAtt` 目标。输出分别使用已核实的 `NamespaceUid`、`AppGroupId`、`JobId`，不能跨资源套取，也不能用名称、逻辑资源 ID 或指向资源自身的普通 `Ref` 代替指定返回属性。
- **上游专用参数按所交付属性的官方类型接入**：调用方用专用参数交付单个属性时，参数 `Type` 跟随该属性的官方类型，属性直接 `Ref` 该参数，不为同一属性另设参数。`AppName` 官方为 String，交付它的专用参数就是 String、`AppName` 直接 `Ref`；不要把 String 属性包成 `Json` 对象再用 `Fn::Select` 按 Key 取键，也不因此补 `NoEcho`。`Json` 外部化只对应官方类型为 Map/List 的属性（如 `MonitorConfig`/`MonitorContacts`，映射见「字段与依赖」），不是所有上游输入的通用包装；`Fn::Select` 能按 Key 取字典只是 ROS 语法能力，不构成把 String 输入改写成对象的依据。套错输入模式会同时造成参数类型与属性绑定偏差，逐属性按[官方属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-appgroup)核对。
- **误绑**：`AppName` 是应用名称，不是启用/暂停一类业务开关；把开关或其他资源的参数绑到 `AppName`，开关取值会被当作应用名称下发。报必填缺失、类型不匹配或输出属性不存在时，只补缺失项与对应绑定，不重写整份模板。
- **输出归属**：AppGroup 已文档化的创建输出仅 `AppGroupId`；`NamespaceUid`、`JobId` 分别属于 Namespace 与 Job，不能从分组上取。AppGroup 普通 `Ref` 语义未被当前依据覆盖，确需使用先核对官方资源定义或 ROS `GetResourceType`。
- **必填性由无 `Default` 表达**：先确定外部化集合＝调用方点名属性＋官方「必须」列为「是」的属性；「补齐全部必填属性」只指「必须」为「是」的项，可选属性不因属性表列出或类型已核对而自动加入，未点名不写入、不外部化。对该集合（含被点名的可选属性与 `Json` 参数）逐项不写 `Default`，创建栈时未传值 ROS 即报错，必填性由此表达；这不是点名 `Required` 字段。调用方仅说明「必填参数」「无默认值参数」或要求逐项外部化时，同样不因此补写 `Required`。ROS 参数级 `Required` 仅在前端体现效果，不影响参数验证，补写它不能使参数变为必填；仅当调用方逐字段明确点名 `Required` 及其取值时才写入，否则属额外元数据，不补写。复核必填性时逐项检查无 `Default`，不把 `Required: true` 当作必填依据（[ROS Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- **描述类元数据只在点名时写入**：模板级 `Description` 与参数内 `Description`、`Label` 等说明字段不属于资源定义；调用方要求「仅使用指定字段、不另加元数据」时它们都属额外元数据，不因「标准模板通常带描述」而写入。区分资源属性：AppGroup/Namespace `Properties` 里的 `Description` 是分组/命名空间的描述，按调用方要求与资源定义写入；模板级/参数级 `Description` 是 ROS 模板语法，二者互不替代，也不因资源支持描述属性而顺手补写模板或参数描述。复核时同时检查模板顶层键与每个参数定义内部（[ROS Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- **取值限制与 `NoEcho` 只在点名时写入**：`AllowedValues` 只写调用方明确列出的取值限制；`AppType`/`AppVersion` 的官方取值 `1`、`2` 与 `MonitorContacts` 长度上限 100 是资源层约束，用于选值与类型核对，不构成参数白名单，未点名时不补 `AllowedValues`/`MinValue`/`MaxValue`。`NoEcho` 等参数内元数据同样逐项落实明确要求，说明类字段见上条。AppGroup/Namespace 外部化的参数类型与元数据取舍本页已覆盖，不必为参数写法加读 Job 调度配置专题（[ROS Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- **模板格式版本键**：ROS JSON 模板顶层的格式版本键是 `ROSTemplateFormatVersion`（必选，官方当前取值 `2015-09-01`），属模板结构组成，不是「不另加元数据」所指的说明性字段，不因该约束省略；不凭记忆或「标准样板」自造顶层键。JSON 能解析只证明语法合法，不证明格式版本键正确（[ROS 模板结构](https://help.aliyun.com/zh/ros/user-guide/template-structure)）。
- Namespace 资源普通 `Ref` 的返回语义未被当前依据覆盖；传递命名空间标识优先用 `Fn::GetAtt` 取 `NamespaceUid`，必须使用 `Ref` 前先核对 ROS schema。
- 创建资源与只读查询资源支持的返回属性分别核对；当前依据未给出 SchedulerX 查询类型，需查官方资源文档或 ROS `GetResourceType`，不推断其输出。

## 易错边界

- 栈报错，或栈成功但任务未落在预期命名空间，按[命名空间排查](knowledge://clouds/aliyun/products/schedulerx/namespace-troubleshooting.md)的症状分支处理，不靠资源名或栈内依赖猜测云端归属。
- 删除应用分组后，其关联任务不能再执行；调整分组前确认影响范围。分组自身哪些属性可原地更新、改绑前核对与验证路径见[排查应用分组故障与配置错误](knowledge://clouds/aliyun/products/schedulerx/app-group-troubleshooting.md)。任务改挂分组、命名空间或更换类型见[任务配置迁移](knowledge://clouds/aliyun/products/schedulerx/job-migration.md)。
- 外部分组不需要 `DependsOn`；同栈创建且属性引用无法表达先后关系时才显式声明，依赖名必须是已声明资源。
- 常见示例不是完整校验规则；未核实项说明边界，不编造约束、错误码或云端结果。

## 官方资料

- [`ALIYUN::SchedulerX::Namespace` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-namespace)
- [`ALIYUN::SchedulerX::AppGroup` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-appgroup)
- [`ALIYUN::SchedulerX::Job` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)
- [SchedulerX 应用管理文档](https://help.aliyun.com/zh/schedulerx/schedulerx-serverless/user-guide/application-management)
