# 核对 SchedulerX 应用分组配置约束与生效条件

本页在已经选择 `ALIYUN::SchedulerX::AppGroup` 后，给出逐属性「允许更新」完整分类、配置取值的生效条件与复核边界。单项「创建前定型还是可原地调整」的判断口径、常用分支与作答结论以[SchedulerX 产品入口](knowledge://clouds/aliyun/products/schedulerx/schedulerx.md)的 `ALIYUN::SchedulerX::AppGroup` 条目为准，本页不重复；字段类型、必填集合与输出见[复用或创建命名空间与应用分组](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)，`ScheduleBusyWorkers` 语义见[繁忙 worker 调度决策](knowledge://clouds/aliyun/products/schedulerx/app-group-busy-worker-scheduling.md)，替代方案与改绑见[排查应用分组故障与配置错误](knowledge://clouds/aliyun/products/schedulerx/app-group-troubleshooting.md)。

## 何时采用

- 入口常用分支未覆盖该属性，或需要逐属性核对「否/是」分类。
- 新建应用分组前需要确定哪些取值不能留到运行后调整。
- 已有分组要改单项配置，先判断这是原地更新、替代方案还是迁移。
- 官方属性表、控制台或既有模板给出的口径冲突，需要确定复核顺序。

## 逐属性「允许更新」分类

按[官方属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-appgroup)「允许更新」列核对的完整分类：

- **否（建组前定型）**：`AppName`、`GroupId`、`Namespace`、`AppKey`、`AppType`、`MaxJobs`、`NamespaceName`、`NamespaceSource`、`ScheduleBusyWorkers`（可选 Boolean）。
- **是（可原地调整）**：`AppVersion`、`Description`、`EnableLog`、`MonitorConfig`、`MonitorContacts`、`NotificationPolicyName`。

## 生效条件

- **写入路径**：「否」项随分组创建写入，没有已核实的原地生效路径；把它们外部化为参数只是取值入口，更新栈时改参数仍是对该属性的变更请求，不能因参数可传新值就当作可原地调整。
- **资源必须创建**：资源绑定的 `Condition` 为假时分组不创建，配置无从生效；资源与输出应按同一业务条件启用，并按 `Conditions` 定义推导，不按条件名猜。
- **云端验证**：模板解析或校验通过只证明语法与绑定可读，不证明配置已按预期生效；以栈事件、应用管理当前配置与任务运行记录核对。
- **不越层归因**：分组容量、worker 接入健康、任务实例并发与子任务并行属不同层；无 worker 或容量不足不能靠改不可更新项绕过，相关排查见[排查应用分组故障与配置错误](knowledge://clouds/aliyun/products/schedulerx/app-group-troubleshooting.md)。

## 查阅与重试边界

- 属性未列、摘录截断、口径冲突、需要官方未给出的默认值或怀疑官方变化时，先查当前[官方属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-appgroup)或 ROS `GetResourceType`；仍无证据不推断，不以控制台可编辑覆盖官方「允许更新」列。可选取值、类型与长度约束见[复用或创建命名空间与应用分组](knowledge://clouds/aliyun/products/schedulerx/namespace-and-app-group.md)。
- 参数、类型或输出错误、栈报错或云端行为不符：按[SchedulerX 产品入口](knowledge://clouds/aliyun/products/schedulerx/schedulerx.md)的「按需查阅与症状索引」路由到对应资源专题，修复后回读绑定、条件与输出，不反复改值或重写整份模板。

## 官方资料

- [`ALIYUN::SchedulerX::AppGroup` 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-schedulerx-appgroup)（必填、类型、允许更新与输出）
- [SchedulerX 应用管理文档](https://help.aliyun.com/zh/schedulerx/schedulerx-serverless/user-guide/application-management)（分组当前配置、worker 接入与机器状态）
- [条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)、[资源（Resources）](https://help.aliyun.com/zh/ros/user-guide/resources)（资源启用与条件语义）
