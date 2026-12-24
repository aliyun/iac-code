# SchedulerX 命名空间配置迁移与既有资源保护

在调用方已给出的 ROS 模板或草稿上调整 `ALIYUN::SchedulerX::Namespace` 时，先区分「允许更新的字段」与「必须保留的既有配置」，再以原始模板为基线做最小差异编辑。可更新性与输出依据 [`Namespace` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-namespace)：`Name`、`Description`、`Uid` 中仅 `Description` 允许更新。入口见[SchedulerX 产品入口](knowledge://clouds/aliyun/products/schedulerx/schedulerx.md)，字段与输出见[复用或创建命名空间与应用分组](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)，条件切换见[按环境复用或条件创建命名空间](knowledge://clouds/aliyun/products/schedulerx/namespace-environment-reuse.md)。通用最小差异纪律见[任务配置迁移](knowledge://clouds/aliyun/products/schedulerx/job-migration.md)。

## 何时采用

- 修改既有命名空间的 `Description`，或把描述改绑到另一个输入参数。
- 修改 `Name` 或 `Uid`，需要判断这是迁移而非原地更新。
- 既有 Namespace 资源或输出要按某个既有条件启用，或改造既有模板的命名空间部分。
- 修改后报错、资源未创建或输出异常，先读[命名空间排查](knowledge://clouds/aliyun/products/schedulerx/namespace-troubleshooting.md)，再决定是否继续最小差异修改。

## 基线与依赖

- 修改对象是模板中已声明的 `ALIYUN::SchedulerX::Namespace`；以调用方原始模板为唯一基线。缺少基线先索取，不凭记忆重建，也不按新建规则补齐既有配置。草稿 `Type` 未解析或资源尚未创建时，仍以草稿为基线，补全类型不等于授权重写其余段落。
- 复用外部命名空间时不改本资源，来源选择见[复用或创建命名空间与应用分组](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)。
- Namespace 是 AppGroup 与 Job 的归属容器；既有 AppGroup 的 `Namespace`、Job 的 `Namespace`/`GroupId` 绑定是既有配置的一部分，不因描述编辑而改变。

## 仅改 Description

最常见的失败是为了改一个属性重写整份模板：即使新模板能通过校验，未请求配置也会丢失，分组/任务绑定与输出跟着改变。

- 只动 `Description` 的取值或绑定，以及请求直接引起的必要配套；`Name`、`Uid` 与其他未请求属性的名称、取值和绑定表达式逐字保留。
- 原 `Description` 为字面量时只改字面量；为 `Ref` 时保留绑定，新文本由调用方在创建/更新栈时传入，不为换文本加 `Default`、改参数名或换成字面量。调用方明确要求模板承载新取值时才改这一处。原模板未声明 `Description` 时，补写该属性及直接必要的参数配套属于本次变更；其余仍逐字保留。
- 其他资源及绑定、`Parameters`、`Outputs`、`Conditions` 与其他模板段原样保留，包括看似未被引用的项；不改逻辑 ID 或参数名，不重排、不补服务默认值、不补齐可选字段。
- 描述更新不需要新增输出、条件、`DependsOn` 或资源，也不删除既有段落。未被点名的可选属性不借机补写；`Uid` 不可更新，由缺失改为显式取值超出请求范围，须调用方明确要求并按迁移决策确认。
- `Description` 改绑输入时只替换该属性引用：输入已声明就直接引用，不重复新增；未声明时按调用方名称与类型补声明 String。原参数定义与命名保留，被替换的旧参数不删除，其余绑定不动（[ROS Parameters 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 描述更新不改变命名空间标识：`NamespaceUid` 不变，输出仍取 `NamespaceUid`，不改输出目标、条件或下游引用。
- 资源或输出按既有条件启用时，只改被点名的 `Condition`，不新造等价条件；定义语义与同条件输出按[按环境复用或条件创建命名空间](knowledge://clouds/aliyun/products/schedulerx/namespace-environment-reuse.md)核对。

## Name/Uid 变更

`Name`、`Uid` 不可更新，不能当作原地改名。改描述、输出名或参数名不改变命名空间标识；调用方要求换标识即属替换命名空间。方案未确认前不改模板，也不擅自新建替代资源：

1. 与调用方确认替代方案（新建再迁移或维持既有），并确认旧资源处置（保留、停用或删除）及 AppGroup/Job 改绑范围。
2. 评估分组与任务改绑：同栈 AppGroup 的 `Namespace`、Job 的 `Namespace` 都指向命名空间标识；Job 的 `Namespace`/`GroupId` 不可更新，任务改绑按[任务配置迁移](knowledge://clouds/aliyun/products/schedulerx/job-migration.md)处理。AppGroup 的 `Namespace` 同样不可原地更新，换命名空间不能按普通调参处理，须先确认替代方案与分组/任务改绑；是否触发资源替换以官方行为与栈事件为准，不按必填性推断可更新性；分支顺序与改绑核对见[排查应用分组故障与配置错误](knowledge://clouds/aliyun/products/schedulerx/app-group-troubleshooting.md)。删除分组后关联任务不能再执行。
3. 逐项核对 `NamespaceUid` 下游引用后再动手。删除旧 Namespace 对分组/任务的影响以官方文档与 ROS 栈事件核实，不臆测级联结果，不为迁移擅自重建或改动既有分组/任务。

## NamespaceUid 下游影响

- 仅改 `Description` 不触发替换，`NamespaceUid` 不变：同栈 AppGroup/Job 的 `Fn::GetAtt`、栈输出与外部系统引用无需调整。
- 新建替代 Namespace 时，以新资源实际返回的 `NamespaceUid` 逐项核对 AppGroup 的 `Namespace`、Job 的 `Namespace`、`Outputs` 与外部系统；说明哪些引用随新值变化、哪些保持不变。外部 UID 参数需调用方提供新值；不假定旧 UID 可复用或引用自动迁移。
- 传递命名空间标识优先用 `Fn::GetAtt` 取 `NamespaceUid`，不用名称、输入 `Uid` 或逻辑资源 ID 代替；普通 `Ref` 语义未被当前依据覆盖，确需使用先核对官方定义或 ROS `GetResourceType`。
- 只改模板绑定不等于云端任务已改挂；旧 Namespace 是否自动删除、任务是否自动改挂，以 ROS 栈事件与官方文档可核实行为为准。

## 差异回读

- 以原模板逐项对照：只有被请求字段及直接必要配套发生变化；未请求资源、参数、输出、条件与绑定逐字一致，输出仍取 `NamespaceUid`；仅改描述时 `Name`、`Uid` 未动。发现第二处未请求变化时先恢复。
- 固定顺序：① Namespace 的 `Type` 与 `Properties`；② `Parameters` 的参数名集合与每个参数内部键、取值；③ `Outputs` 的输出名、`Fn::GetAtt` 目标与 `Condition`；④ `Conditions` 的条件名与定义；⑤ 其他资源绑定、`DependsOn` 与其余段落。
- 涉及 `Name`/`Uid` 时，确认已取得调用方对替代方案、分组/任务改绑与旧资源处置的确认，并说明 `NamespaceUid` 下游影响。
- 模板校验通过不代表既有配置已保留或云端归属正确；结合 ROS 栈事件与控制台核实，未查看云端时只列待验证项，不编造错误码或云端结果。

## 官方资料

- [`ALIYUN::SchedulerX::Namespace` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-namespace)
- [`ALIYUN::SchedulerX::AppGroup` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-appgroup)
- [`ALIYUN::SchedulerX::Job` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)
- [SchedulerX 产品文档](https://help.aliyun.com/zh/schedulerx/)
