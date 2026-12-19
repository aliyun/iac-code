# 委派管理员配置迁移与既有委派保护

产品入口见[阿里云资源管理（Resource Management）](knowledge://clouds/aliyun/products/resourcemanager/resourcemanager.md)「核心选型」。本页处理企业已在栈外为资源目录成员登记了某可信服务委派管理员后，要把该治理配置迁入 ROS 模板时的复用/新增分流、两个不可更新属性的变更处置与既有委派保护顺序；字段细节与可运行示例查[ALIYUN::ResourceManager::DelegatedAdministrator 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-delegatedadministrator)。资源目录开通与条件边界见[按条件开通资源目录](knowledge://clouds/aliyun/products/resourcemanager/resource-directory-conditional.md)；角色迁移的同类分流可对照[迁移栈外角色进栈与既有角色保护](knowledge://clouds/aliyun/products/resourcemanager/migrate-existing-role.md)，字段与返回值按本类型重新核对。

## 何时采用：先分复用与栈内新增登记

`ALIYUN::ResourceManager::DelegatedAdministrator` 的官方用途是添加委派管理员账号：`AccountId` 指定资源目录中成员的阿里云账号 ID，`ServicePrincipal` 指定可信服务的标识符，两者组合成「哪个成员为哪个可信服务」的一条委派登记。迁移前先按真实诉求分流，两条路径不混用：

- **复用既有委派**：治理配置已在栈外生效，模板只需传递该事实，不需要栈管理生命周期。不声明本资源；由调用方先经产品管理入口或对应 API 核实「成员账号 + 可信服务」已有登记且当前有效，再经两个专用输入参数分别传入已核实的 `AccountId` 与 `ServicePrincipal` 供下游引用或输出。两个值语义不同：不把同一个值抄入两个属性，不互替，也不挪用资源组 ID、角色 `RoleId`/`Arn`、管控策略 `PolicyId` 或目录企业管理账号输出。
- **栈内新增登记**：成员账号与可信服务组合尚不存在，且确需由栈创建并管理这条委派关系时，才声明本资源并填写两个必填属性。创建成功只证明登记动作按模板执行，不证明栈接管了栈外既有委派；同组合已存在时的实际结果未证实。
- **变更诉求先分清**：只是把治理记录纳入模板而委派本身不变，优先走复用；确需更换成员账号或可信服务，才进入新增组合与切换流程，不能当成原资源属性的原地调整。

误判信号：把「想把既有委派迁入模板」直接写成「在栈里声明同值资源即接管」。同值声明不证明栈接管，也不证明删除栈不影响原委派；未核实前不得据此更换成员账号或可信服务。条件分支下资源与输出的引用处置沿用入口「关键约束与排查」的通用规则：预期跳过时逐项同条件跳过，或改用调用方提供的已核实标识，不为消错删条件或强行创建。

## 官方能力与依赖边界

- 委派管理员账号用于资源目录的管理账号把成员设置为可信服务的委派管理员：设置成功后该成员获得管理账号授权，可在该可信服务中访问资源目录组织和成员信息并在组织范围内做业务管理，从而分离组织管理与业务管理。见[委派管理员账号](https://help.aliyun.com/zh/resource-management/resource-directory/user-guide/manage-a-delegated-administrator-account)。
- 使用边界：只有部分可信服务支持委派管理员账号；只有资源目录的管理账号及其下具备相应权限的 RAM 用户或 RAM 角色可以添加或移除；委派管理员账号只能是资源目录的成员，不能是管理账号；各可信服务允许添加的数量由该服务定义。`ServicePrincipal` 按官方可信服务说明逐值核对，不把成员账号 ID、服务显示名、ROS 类型名或另一资源输出当它的取值。
- 栈外核验与权限：由管理账号登录资源管理控制台，进入「可信服务」页面，单击目标可信服务「操作」列的「管理」，在「委派管理员账号」区域核对目标成员；添加/移除所需的权限动作包括 `resourcemanager:RegisterDelegatedAdministrator` 与 `resourcemanager:DeregisterDelegatedAdministrator`，具体权限策略以官方说明为准。
- 组合部署时先核对资源目录已启用且目标账号已是成员；官方摘录未给出本资源与其他资源管理资源之间的固有栈依赖，不臆造前置关系或输入互换。
- 产品文档说明移除委派管理员后，该账号将不能在可信服务中访问资源目录组织和成员信息，且可能影响可信服务正常使用；但 ROS 资源定义摘录未说明删除栈或删除该 ROS 资源是否等价执行产品侧移除，不能据此规划迁移或退役。

## 不可更新属性的迁移处置

官方定义证实：`AccountId`、`ServicePrincipal` 均为 String、必填、不允许更新；`Fn::GetAtt` 返回 `DelegationEnabledTime`（设置为委派管理员账号的时间戳）、`AccountId`、`ServicePrincipal`。更换委派成员账号或可信服务不能当作原地调整，按序处置：

1. 直改模板提交前，先经[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-delegatedadministrator)或 ROS `GetResourceType` 核实实际更新行为是替换重建、拒绝还是失败；均未说明时标注「未核实，需查询官方 schema」，不先行提交。
2. 若替换或重建为新建登记，`DelegationEnabledTime` 反映设置为委派管理员账号的时间，新实例按实际返回核对，不沿用旧值推断；逐项核对 `Fn::GetAtt` 引用这三项输出的模板 Outputs、其他资源属性与外部系统固化值，先安排引用迁移或同步修改。
3. 确认处置与下游影响可接受后再改模板，以栈事件和实际返回核对；需要标识时用上述 `Fn::GetAtt` 输出，官方摘录未给出 `Ref` 对本资源的返回语义，不假定 `Ref` 可替代。

## 既有委派保护顺序

确需迁入栈管理而纳管行为未获证实时，按核对与新建保护既有委派，顺序不可颠倒，不臆造接管或删除效果：

1. **盘点并冻结旧委派**：记录成员账号、可信服务、启用时间（如可得）、登记途径与依赖该委派的业务；盘点所有下游引用，迁移窗口内不通过控制台或其他栈修改同一组合。
2. **先核实实际行为**：既有委派的导入、纳管、同值声明与删除效果，以及修改两个不可更新字段的实际计划未证实时，先查资源定义或 ROS `GetResourceType`；均无结论时保持复用或栈外管理，不删除既有委派腾位，也不假设失败或成功。
3. **按分流落地**：只复用时不声明资源，经专用参数传入已核实标识；确需栈管生命周期且组合不存在时才新增声明，两项必填输入分别绑定调用方核实后的值，取值与既有委派逐项核对，不因「值相同」推定接管或幂等。
4. **验证后再切换**：新增登记后以栈事件与实际返回核对 `AccountId`、`ServicePrincipal`、`DelegationEnabledTime`，并按可信服务要求验证业务能力；仅复用时先核实既有登记与下游参数，不因模板存在推定云端委派状态。
5. **逐项切换下游引用**：把确需跟新组合的引用改为新资源返回值或对应专用参数；旧委派仍被引用时保留旧声明或栈外管理，不用「模板已改」代替逐项验证。
6. **退役前核实删除效果**：确认无残留旧引用后，再核实删除旧 ROS 资源或删栈是否解除产品侧委派；未证实前不执行删除，也不把删栈当作保护性回滚。回滚时先确认旧委派仍存在且引用未变，不通过再次声明同值资源推断恢复。

## 易错边界

- 把「想复用」当「要新增」：误声明资源可能造成重复登记或与既有委派冲突。
- 把同值声明当接管：与既有委派取值相同的资源声明既不证明栈接管，也不证明删除栈不影响原委派。
- 直接改不可更新属性：更换成员账号或可信服务前未核实实际更新行为，可能触发替换、被拒绝或影响旧委派。
- 误信删栈必然解除或不解除委派：官方摘录未覆盖，两个方向都不据此规划迁移或退役。
- 字段互替或输出误用：`AccountId` 与 `ServicePrincipal` 语义不同；需要返回值时用 `Fn::GetAtt` 取实际属性，不用新登记时间替代旧启用时间。

## 未核实清单

以下内容官方来源未覆盖，正文与模板都不推断补写；查询入口为[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-delegatedadministrator)、ROS `GetResourceType` 与[资源管理产品指南](https://help.aliyun.com/zh/resource-management/)：

- 栈外既有委派的导入或纳管机制；同组合已存在时栈内声明的实际结果。
- 删除栈或删除资源是否解除委派；`DelegationEnabledTime` 是否随之变化。
- 两个不允许更新属性的实际更新行为（替换重建、拒绝还是失败）。
- `ServicePrincipal` 可信服务清单与取值格式；目标账号入目录的校验行为。
- 栈外核实与调用的对应 API 名称、请求参数与返回格式。

依据：[ALIYUN::ResourceManager::DelegatedAdministrator 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-resourcemanager-delegatedadministrator)（添加语义、两个必填且不允许更新的 String 属性与返回值）；[委派管理员账号](https://help.aliyun.com/zh/resource-management/resource-directory/user-guide/manage-a-delegated-administrator-account)（产品用途、权限与成员边界、部分服务支持、数量限制、移除影响）。纳管、导入、同值声明、栈删除与不可更新字段实际替换行为未在上述来源中证实。
