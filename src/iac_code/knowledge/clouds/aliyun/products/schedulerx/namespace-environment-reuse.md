# 按环境复用或条件创建 SchedulerX 命名空间

同一份 ROS 模板服务多套环境时，本页处理命名空间来源在「栈内新建」与「复用外部 UID」间切换，并保持分组、任务绑定与输出一致，依据[条件](https://help.aliyun.com/zh/ros/user-guide/conditions)、[资源](https://help.aliyun.com/zh/ros/user-guide/resources)与[Fn::If](https://help.aliyun.com/zh/ros/user-guide/function-if)。入口见[SchedulerX 产品入口](knowledge://clouds/aliyun/products/schedulerx/schedulerx.md)，字段与输出见[复用或创建命名空间与应用分组](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)。

## 何时采用

- **条件切换**：多套环境共用归属链，差异只在命名空间来源，且能用一个显式业务开关表达「新建/复用」。Namespace 仅在新建分支被 `Condition` 启用；复用分支不声明该资源，也不用它查询既有命名空间。
- **固定来源**：所有环境都复用时，`Namespace` 直接绑定调用方确认的外部 UID 参数；都由栈创建时，直接声明 Namespace，下游取 `NamespaceUid`。固定来源不加条件。
- **拆分模板**：差异涉及资源集合、分组关系、治理策略、所有权、审批或更新路径；不要用复杂条件网掩盖不同业务拓扑。
- 既有 UID、分组归属、输出切换或条件可维护性确认不了，先补核对或拆分模板。

## 条件与绑定一致性

- 先核对 `Conditions` 的函数、参数引用、比较值与操作数顺序，再按给定输入推导条件值；不要按条件名或“生产/测试”字面含义猜分支。若条件定义为“创建命名空间”，测试输入应使条件为 true，生产复用输入应使条件为 false。
- 资源或输出 `Condition` 为 true 时才启用；为 false 时 Namespace 不创建，不能按 UID 冲突、归属错误或云端创建失败排查。
- `DependsOn` 只表达栈内顺序，不能证明外部命名空间或分组存在；外部 UID 与分组 ID 不能作为 `Ref`、`Fn::GetAtt` 或 `DependsOn` 目标。
- Namespace 资源的 `Condition` 绑定“本环境由栈创建命名空间”；条件为 false 时，下游不能硬读取其 `Fn::GetAtt` 输出。
- AppGroup 与 Job 的 `Namespace` 按同一条件，在新建 `NamespaceUid` 与外部 UID 参数间切换。可用 `Fn::If`，也可用相反条件启用两套资源；不要把 `ALIYUN::NoValue` 放在复用分支，该绑定必填，复用分支应返回外部 UID。
- AppGroup 是否条件创建取决于各环境是否需要创建分组，不照抄 Namespace 的条件名。若测试同栈创建、生产复用外部分组，Job 的 `GroupId` 按同一业务条件在 `AppGroupId` 与外部分组 ID 参数间切换；若两个分支复用同一外部分组，确认其属于实际使用的命名空间。
- 只在新建分支有意义的 Namespace UID 输出与资源使用同一 `Condition`；两类环境都需要的输出，按同一条件切换到新建 `NamespaceUid` 或外部 UID，或分别启用两个输出。AppGroup/Job ID 输出也核对资源是否在该分支创建，被跳过的资源不能被无条件输出读取。
- 属性引用已表达创建顺序时不额外加 `DependsOn`；只有改用参数共享且引用无法表达先后关系时才显式声明。改造既有模板只改被点名条件绑定与请求直接引起的绑定、输出切换，其余段落原样保留，见[命名空间配置迁移](knowledge://clouds/aliyun/products/schedulerx/namespace-migration.md)。
- `Fn::If` 可用于 `Resources` 与 `Outputs` 属性值，按条件返回其中一个值，并可用 `ALIYUN::NoValue` 删除相应属性；本场景的 `Namespace` 与输出 UID 需要实际取值，不用该伪参数删除必填绑定。未选中分支是否求值、嵌套 `Fn::GetAtt` 的执行细节未见依据完整说明，先核对[Fn::If](https://help.aliyun.com/zh/ros/user-guide/function-if)。

## 复用前置与回读

- 外部命名空间、分组归属、worker 可用性与所有者授权先按[复用或创建命名空间与应用分组](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)核对；复用走参数传入，不接管同 UID 资源，也不自行生成 UID。两套参数来源可区分，避免误用另一环境的命名空间或分组输入；同一环境运行时两个分支互斥。
- 若同一输出在复用分支也返回 UID，确认外部 UID 参数会在对应栈创建或更新时提供；不因未被选中自动免填。
- **新建分支（true）**：Namespace 创建；`Name` 已提供；未指定 `Uid` 时不自行补；AppGroup/Job 的 `Namespace` 取 `NamespaceUid`；相关输出读取该输出或按同一条件启用。
- **复用分支（false）**：Namespace 不创建；AppGroup/Job 的 `Namespace` 切换到外部 UID；外部分组同属该命名空间；输出被同条件跳过或切换到外部 UID。
- **一致性回读**：逐项列出 Namespace、AppGroup 的 `Namespace`、Job 的 `Namespace`/`GroupId`、相关输出的 `Condition` 或 `Fn::If`，确认同一业务语义；发现串用条件、串用环境参数或硬引用时，只修对应绑定与输出。

## 易错边界

- 只给 Namespace 资源加条件，而 AppGroup/Job 与输出仍硬指向其 `Fn::GetAtt`，复用环境会引用未创建资源；这不是 UID 冲突或归属错误，先按条件语义排查，见[命名空间排查](knowledge://clouds/aliyun/products/schedulerx/namespace-troubleshooting.md)。
- 用不同条件控制资源与下游，或只按条件名匹配，容易造成创建与复用意图不一致。
- 模板校验通过不代表外部资源存在、归属正确、worker 可用或云端任务已改挂；结合 ROS 栈事件与控制台核实，未查看云端时只列待验证项。
- 跨分支切换涉及不可更新字段时按迁移处理，先确认旧资源处置与下游引用，见[任务配置迁移](knowledge://clouds/aliyun/products/schedulerx/job-migration.md)。

## 官方资料

- [`ALIYUN::SchedulerX::Namespace` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-namespace)
- [条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)
- [资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)
- [Fn::If 函数](https://help.aliyun.com/zh/ros/user-guide/function-if)
- [`ALIYUN::SchedulerX::AppGroup` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-appgroup)
- [`ALIYUN::SchedulerX::Job` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-job)
