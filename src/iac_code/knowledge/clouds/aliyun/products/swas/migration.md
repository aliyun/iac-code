# 存量实例迁移决策

相关选型与产品入口：[轻量应用服务器产品指南](knowledge://clouds/aliyun/products/swas/swas.md)。

## 何时采用

希望把控制台手工创建的存量轻量应用服务器纳入资源栈管理时，先区分两条路径：只读引用与新建迁移。查询到旧实例不等于接管旧实例，路径选错会导致误以为改模板或删栈就能变更、释放旧实例。

## 只读引用不等于纳管

- [DATASOURCE::SWAS::Instances](https://help.aliyun.com/zh/ros/developer-reference/datasource-swas-instances)（批量）与 [DATASOURCE::SWAS::Instance](https://help.aliyun.com/zh/ros/developer-reference/datasource-swas-instance)（单台）都是只读查询：把旧实例写进数据源不会改变其归属、生命周期与计费，旧实例的变更、续费与释放仍需在栈外通过控制台或 API 负责。
- 修改模板中数据源的筛选属性只会改变查询范围；删除资源栈只会移除查询引用，不会停机或释放旧实例。
- 创建类资源按模板新建实例，而不是认领旧实例；即使按旧实例的同配置编写，得到的也是另一台独立计费的新实例，旧实例继续存在并计费。
- 数据源查询不迁移数据，也不接管计费。

## 迁移前建立配置基线

1. 按 `InstanceIds` 列表（1–100 个实例 ID）或 `ResourceGroupId` 圈定存量实例做只读查询，可叠加 `InstanceName`、`PlanType`、`Status` 缩小范围；超过 100 台分批查询。`PlanType` 可能值为 `NORMAL`、`CAPACITY`、`PREVIOUS`、`MULTI_IP`、`INTERNATIONAL`；`Status` 可能值为 `Pending`、`Starting`、`Running`、`Stopping`、`Stopped`、`Resetting`、`Upgrading`、`Disabled`（均为资源 schema 的完整 AllowedValues）。
2. 从返回的 `Instances` 详情整理配置基线：`PlanId`（套餐）与 `ResourceSpec`（CPU、内存、盘等资源规格）确定新建实例的计算、存储与网络能力组合；`Image`（镜像信息）确定操作系统与应用环境；`PublicIpAddress` 与 `InnerIpAddress`（公网/内网 IP）用于梳理依赖旧 IP 的域名解析、白名单与上游配置，形成切换清单。同时记录 `ResourceGroupId`、`ChargeType`、`Status`、`BusinessStatus`、`DisableReason`，核对归属、计费与当前可用性。
3. `RefreshOptions` 默认 `Never`，栈更新不刷新查询结果；迁移期间需要旧实例最新状态时显式设 `Always`，避免基于过期基线决策。
4. 新建前按[套餐与镜像查询](knowledge://clouds/aliyun/products/swas/availability.md)确认基线中的套餐与镜像在目标地域仍可用；复制已配置的应用环境优先使用旧实例的自定义镜像，并自行验证数据完整性。

## 输入绑定与输出取值差异

- `DATASOURCE::SWAS::Instances` 的输入是 `InstanceIds`（`List`），`DATASOURCE::SWAS::Instance` 的输入是 `InstanceId`（必填 `String`），两者不可混用。
- 属性名与参数名分开核对：属性名由资源 schema 固定，外部输入参数名由调用方决定。调用方要求传入某属性（如 `InstanceIds`）只是对属性取值的要求，即使措辞强调额外或另行传入，也不等于指定了同名参数；只有调用方明确声明参数名称，或指名用某个参数承接该输入时，才直接使用该参数名。未显式命名的参数一律按调用方给出的命名约定确定，不要默认把属性名当参数名。`Properties` 的键始终用 schema 属性名，`Ref` 绑定实际声明的参数名，不要换用其他参数或另一资源的输入；参数命名变化时同步核对输出等下游引用。
- 必填语义由不设置 `Default` 表达：参数没有默认值时，创建资源栈未传入该值会报错。参数属性 `Required` 仅影响控制台前端的必填展示，不参与参数校验，表达必填不需要添加它（[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)）。
- 查询结果通过 `Fn::GetAtt` 读取数据源实际返回的属性（`InstanceIds` 或 `Instances`）；`Ref` 数据源资源自身或回显输入参数都拿不到查询结果，也不用输入参数替代返回值。
- `Instances` 数据源的返回属性只有 `InstanceIds` 与 `Instances`（详情列表）；套餐、镜像、IP 等单机字段要从 `Instances` 列表元素中取，不能对数据源顶层直接 `Fn::GetAtt` 这些字段。单实例数据源则直接返回 `PlanId`、`ImageId`、`PublicIpAddress` 等平铺字段。
- 镜像字段按资源分别核对：批量数据源的列表元素给出 `Image`（Map）镜像说明；单实例数据源同时返回平铺 `ImageId` 与 `Image` 镜像说明字段。取镜像 ID 或镜像明细时按各自资源定义的属性名、类型与层级取值；`Image` 是 Map 类型的镜像说明信息，不是字符串镜像 ID，不能把整个 Map 当作镜像 ID 传给创建类资源或输出，镜像明细按官方资源定义的内部字段解析。创建类资源支持的属性也与只读查询不同，不要把一者的属性名套到另一者上。

## 切换与旧实例保护

- 只需引用信息（IP、状态、规格、资源归属）供其他资源或输出使用时，保持只读路径，不做迁移；旧实例的变更与释放仍在栈外操作。
- 确需栈内统一创建、变更和释放时，按配置基线用创建类资源新建实例，自行规划并验证数据搬迁（备份恢复、自定义镜像等）与流量切换（域名解析、上游访问配置）。切换顺序：按基线新建 → 部署并同步数据 → 切换域名解析或上游流量 → 验证业务 → 再处置旧实例。
- 新建实例不会继承旧实例的系统盘与数据盘内容：数据盘与实例绑定、不能卸载转移，快照也不能导出（约束见[产品指南](knowledge://clouds/aliyun/products/swas/swas.md)的资源边界与[挂载数据盘](https://help.aliyun.com/zh/simple-application-server/user-guide/attach-a-data-disk)）。数据搬迁按自定义镜像或应用级备份恢复自行完成，切换前逐项校验数据完整性，不能假设查询或新建动作已经复制数据。
- 实例创建后分配的固定公网 IP 不能更改，也不能转移给新实例；新实例使用自己的公网 IP，切换方案要覆盖访问入口更新。
- 切换验证完成前保留旧实例用于回退，不要提前释放；过渡期新旧实例各自计费，计费口径见[计费项](https://help.aliyun.com/zh/simple-application-server/product-overview/billable-items)。验证通过后再在栈外决定旧实例续费或释放，避免长期双份计费；重要数据先备份。删除新栈只影响栈内新建的实例，不处置栈外旧实例。
- 只读引用不延长旧实例的到期时间，也不代它续费；包年包月旧实例的到期与续费仍在栈外跟踪（[计费项](https://help.aliyun.com/zh/simple-application-server/product-overview/billable-items)），避免回退窗口内旧实例因到期被处置；具体到期与保留口径以官方计费说明为准。

## 易错边界

- 误以为数据源读到旧实例就已纳管，或改模板、删栈即可变更、释放旧实例——旧实例生命周期始终在栈外。
- 误以为按同配置写创建类资源就是认领旧实例，实际会多出一台新实例和一份账单。
- 把 `InstanceIds` 列表当 `InstanceId` 字符串传入，或对 `Instances` 数据源直接取单机字段，都会导致输入或输出错误。
- 把「要求传入 `InstanceIds` 属性」误读成「参数名就是 `InstanceIds`」，参数命名与 `Ref` 绑定随之偏离调用方约定；先按约定确定参数名，再绑定资源属性。给参数添加 `Required` 以为能强制必填，实际它不改变校验。
- 忽略默认 `Never` 刷新策略，用过期查询结果做迁移基线。

固定公网 IP 的产品口径见[产品概述](https://help.aliyun.com/zh/simple-application-server/product-overview/what-is-simple-application-server)。
