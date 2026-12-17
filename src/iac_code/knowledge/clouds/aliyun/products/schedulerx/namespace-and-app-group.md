# 复用或创建 SchedulerX 命名空间与应用分组

命名空间字段与输出依据 [`ALIYUN::SchedulerX::Namespace` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-namespace)，应用分组字段依据 [`ALIYUN::SchedulerX::AppGroup` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-appgroup)，控制台操作与 worker 状态依据[应用管理文档](https://help.aliyun.com/zh/schedulerx/schedulerx-serverless/user-guide/application-management)。产品入口与核心选型见[SchedulerX 产品入口](knowledge://clouds/aliyun/products/schedulerx/schedulerx.md)。

调用方已给出模板或草稿时（即使 `Type` 未解析、资源尚未创建），本页只用于字段、参数与输出核对；改造范围、既有配置保留规则与条件改绑先读[命名空间配置迁移与既有资源保护](knowledge://clouds/aliyun/products/schedulerx/namespace-migration.md)，不要按新建规则重写既有段落。

## 何时采用

- **复用已有命名空间和应用分组**：分组、worker 接入和权限已经稳定时适用。模板只声明 `ALIYUN::SchedulerX::Job`，`Namespace` 和 `GroupId` 通过 String 参数或调用方直接提供的取值传入；两者必须属于同一命名空间，创建任务前确认外部资源状态。不要为了形成依赖而重复创建等价资源。
- **同栈创建命名空间**：需要把命名空间纳入同一份 ROS 模板管理时适用。先声明 `ALIYUN::SchedulerX::Namespace`，任务 `Properties.Namespace` 用 `Fn::GetAtt` 取该资源的 `NamespaceUid`。
- **应用分组缺失**：仅靠 `ALIYUN::SchedulerX::Job` 无法解决。任务资源只消费 `GroupId`，不创建应用分组；可在 SchedulerX 控制台的应用管理中创建，或使用 `ALIYUN::SchedulerX::AppGroup` 资源。任务运行还依赖该分组下有可用的客户端机器（worker）。
- **同一模板跨环境**：生产复用既有命名空间、测试由栈新建时，不能只给 Namespace 资源加启用条件；下游绑定与输出的一致切换见[按环境复用或条件创建命名空间](knowledge://clouds/aliyun/products/schedulerx/namespace-environment-reuse.md)。

## 依赖与准备

- `ALIYUN::SchedulerX::Namespace` 用于创建命名空间，不是外部资源的只读查询。`Name` 为 String、必填且不可更新；`Description` 为 String、可选且可更新；`Uid` 为 String、可选且不可更新，取值须全局唯一。官方建议使用 UUID，但调用方未指定时不要自行生成并填入。`Fn::GetAtt` 的输出属性为 `NamespaceUid`。以既有命名空间为变更对象的描述更新保留规则与名称/UID 迁移决策见[命名空间配置迁移与既有资源保护](knowledge://clouds/aliyun/products/schedulerx/namespace-migration.md)。
- `ALIYUN::SchedulerX::AppGroup` 的 `AppName`、`GroupId`、`Namespace` 为必填，输出 `AppGroupId`。`GroupId` 即应用（分组）的唯一标识，客户端初始化时使用的也是该值。同栈创建命名空间和分组时，分组的 `Namespace` 用 `Fn::GetAtt` 取命名空间资源的 `NamespaceUid`，任务的 `GroupId` 可取分组资源的 `AppGroupId`；若改为与分组资源共用同一个参数，应在任务上显式声明 `DependsOn` 指向分组资源，仅靠同名参数无法建立创建顺序。
- `ALIYUN::SchedulerX::Job` 的 `Namespace` 必填，指向任务所在命名空间的标识；`GroupId` 必填，指向同一命名空间内的应用分组。二者不匹配会导致任务归属错误或创建失败。
- 命名空间不在本栈创建时，`Namespace` 可由已声明的 String 参数或调用方提供的值传入；此时无法通过栈内依赖保证其存在。外部分组 ID 不是栈内资源名，不能作为 `Ref`、`Fn::GetAtt` 或 `DependsOn` 的资源目标使用。

## 参数与输出核对

输入参数或输出报错时，不要只检查 JSON 语法，按以下顺序定位并做最小修复：

1. **先解码资源逻辑 ID**：调用方用「`X` 对应 SchedulerX 产品的 Namespace」指派资源时，紧邻「对应」左侧的 `X` 原样就是 `Resources` 的资源键，不改写、不翻译、不换同义词；句尾的 `Namespace` 只用于确定 `Type: ALIYUN::SchedulerX::Namespace`，不是逻辑 ID。开头的业务场景句只说明用途，不是逻辑 ID：指代句已给出 `X` 时，不要把场景词意译、翻译或缩写成新的英文资源键；只有全篇确实没有指代句时才自定可读逻辑 ID，此时也不要把属性名、输出名或产品类型短名当逻辑 ID。锁定资源键后，未单独命名的参数按「`X`+属性原名」命名，资源 `Condition` 挂载的键、`Fn::GetAtt` 第一项与输出 `Value` 的 `Fn::GetAtt` 目标同用这个 `X`；逐项回读确认这些位置没有被场景词、产品类型短名、属性名、输出名或另一资源替换。发现错位时，先把它们统一改回 `X` 并同步核对绑定与输出目标，不重构无关资源（[资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)）。
2. **逐资源核对属性绑定**：先落实调用方明确指定的属性与参数映射，再核对其余参数的命名规则和下游 `Ref`、`Fn::GetAtt`，确认没有误用另一资源或业务开关的输入。Namespace 的 `Name`、`Description`、`Uid` 均为 String，经参数传入时参数 `Type` 也用 String；只修错误映射，未要求修改的参数、资源和输出保持原样。
3. **逐参数建立允许键清单**：调用方限定“仅使用要求字段”或等价范围时，限制适用于每个 `Parameters.<参数名>` 内部，不只是模板顶层 `Metadata`。先逐项列出明确要求的参数键，再写入模板；未要求的 `Description`、`Default`、`Required` 或其他元数据不自行补入。`Properties.Description` 是 Namespace 的可选资源属性，`Parameters.<参数名>.Description` 只是参数说明，要求传前者并不授权添加后者；官方属性表中的描述文字也不是必须复制的参数定义。参数语法见[ROS Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)。该封闭清单只适用于调用方明确限定字段的场景，未限定的既有模板不据此删除既有配置。
4. **区分资源属性必填与外部输入必填**：`Name` 是 Namespace 的必填属性，`Description`、`Uid` 是可选资源属性；调用方要求所有外部输入是“无默认值的必填参数”时，包括可选属性对应的参数在内，落实为各参数不写 `Default`，创建或更新栈时未收到取值且无默认值即报错。不要把该要求自动转成参数级 `Required` 键：`Required` 仅控制前端必填展示，不承担取值校验；调用方仅写“必填参数”不等于点名该键。未点名时不添加，调用方限定字段范围时按第 3 条删除未点名的 `Required`，并保留参数名、类型与既有绑定（[ROS Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
5. **按资源类型核对输出**：先确认 `Fn::GetAtt` 第一项是第 1 条锁定的资源键，再核对当前类型的返回属性。`Uid` 是创建 Namespace 时的可选输入，`NamespaceUid` 才是该资源已核实的 `Fn::GetAtt` 输出；AppGroup 使用 `AppGroupId`，Job 已文档化的创建输出为 `JobId`，不能跨资源套取，也不能用名称、逻辑资源 ID 或指向资源自身的 `Ref` 代替指定返回属性。引用前确认目标资源和属性均已声明。草稿 `Type` 未解析但输出已给出 `Fn::GetAtt` 属性时，可先用该属性反查候选创建类型（`NamespaceUid` 对应 `ALIYUN::SchedulerX::Namespace`），再按用途确认由栈创建还是只读查询。创建资源与只读查询资源各自支持的返回属性应分别核对；当前依据未给出 SchedulerX 查询类型，不能从创建资源推断其输出，需查 [ROS 官方文档](https://help.aliyun.com/zh/ros/)或 ROS `GetResourceType`。输出条目的键名按调用方给出的输出名写；`Label`、`Description` 等输出字段只在点名时写入，调用方限定「仅使用要求的字段」时不得补写。
6. **按清单回读**：多出的参数键只删除该键，缺绑定或串绑定则修对应引用，不为消除报错而改名、加默认值或重构无关资源。修正后逐个回读参数定义、属性绑定和输出目标；只检查有无 `Default` 或验证 JSON 可解析，无法发现多写的参数键。

## 易错边界

- 新建命名空间或任务时栈报错，或栈成功但任务未落在预期命名空间，按[排查命名空间创建与任务归属](knowledge://clouds/aliyun/products/schedulerx/namespace-troubleshooting.md)的症状分支处理，不靠资源名或栈内依赖猜测云端归属。
- 对 Namespace 资源使用 `Ref` 的返回语义未被当前依据覆盖；传递命名空间标识时优先使用已文档化的 `Fn::GetAtt` 取 `NamespaceUid`，必须使用 `Ref` 前先核对当前 ROS schema。
- 删除应用（分组）后，其关联的任务将不能再执行；调整分组前先确认关联任务的影响范围。任务改挂分组、命名空间或更换类型的迁移决策见[任务配置迁移与既有配置保护](knowledge://clouds/aliyun/products/schedulerx/job-migration.md)。
- 分组由外部提供时不需要 `DependsOn`；同栈创建且属性引用无法表达先后关系时才显式声明，依赖名必须是已声明资源。
- 已有官方依据的 Namespace `Name`、`Description`、`Uid` 与 `NamespaceUid` 直接沿用，不为同一事实重复搜索。仅在摘录不完整、文档口径冲突、涉及未覆盖属性或需确认当前定义时，查询 [Namespace 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-namespace)、[AppGroup 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-appgroup)或 ROS `GetResourceType`；不要把常见示例当成完整校验规则。文档或元数据服务暂时不可用不等于资源或属性不受支持；未核实项应说明证据边界，不编造约束、错误码或云端结果。

## 官方资料

- [`ALIYUN::SchedulerX::Namespace` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-namespace)
- [`ALIYUN::SchedulerX::AppGroup` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-appgroup)
- [`ALIYUN::SchedulerX::Job` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)
- [SchedulerX 应用管理文档](https://help.aliyun.com/zh/schedulerx/schedulerx-serverless/user-guide/application-management)
