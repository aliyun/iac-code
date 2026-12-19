# 人工智能平台 PAI

人工智能平台 PAI（Platform of Artificial Intelligence）是阿里云面向企业客户和开发者的一站式 AI 研发平台，覆盖模型开发、模型训练和模型部署。官方资料将核心能力概括为 DSW 交互式建模、Designer 拖拽式可视化建模、DLC 分布式训练和 EAS 模型在线部署（[什么是人工智能平台 PAI](https://help.aliyun.com/zh/pai/product-overview/what-is-machine-learning-platform-for-ai)）。本入口聚焦已整理的 PAI 工作空间、成员、DSW 实例与签名注册 ROS 资源，按下表选型；PAI 还有其他能力与资源，不能因本入口未展开而推断其不存在。

## 核心选型

按业务目标或故障现象打开对应专题，一次只读需要的那一篇。专题标注“已核实”的字段已对照官方资源页，可直接作为 schema 依据，不必为确认这些字段再抓取官方页面或加读其他专题。

| 业务目标 | 采用 | 判断要点 |
| --- | --- | --- |
| 需要由本栈创建 DSW 所属的 PAI 工作空间 | `ALIYUN::PAI::Workspace` | 工作空间是成员登记与 DSW 实例归属的协作单元；复用已有还是同栈创建按生命周期所有权选择，创建前定稿项与字段约束见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)。 |
| 把用户加入 PAI 工作空间，或排查加入后仍看不到 DSW 开发机 | `ALIYUN::PAI::Member` | 登记前先判别对象：工作空间创建者已自动成为负责人且该角色不可删除，不靠再登记取得负责人身份；受邀协作的 RAM 用户先按官方成员名单核对，未登记才按预期完整角色列表登记。判别与名单核对方式见[判别 PAI 工作空间成员登记对象](knowledge://clouds/aliyun/products/pai/identify-workspace-member-registration-targets.md)。登记成功不等于 DSW 可见或授权；配置与排查见[排查成员加入后看不到 DSW 开发机](knowledge://clouds/aliyun/products/pai/troubleshoot-member-dsw-visibility.md)。该资源用于添加用户到工作空间，不是只读查询。 |
| 栈外已有成员要改由资源栈维护角色 | `ALIYUN::PAI::Member` | 先按官方工作空间成员管理入口核对现有用户、工作空间与完整角色基线，并判别资源栈是否应拥有这条成员关系；接管、角色覆盖与删栈后果未确认前，不把新建登记当作迁移完成，也不承诺保护既有成员。字段更新边界与未知服务行为见[迁移已有 PAI 工作空间成员到资源栈](knowledge://clouds/aliyun/products/pai/migrate-existing-workspace-member-to-stack.md)。 |
| 需要注册业务签名，并由资源栈登记注册结果 | `ALIYUN::PAIPlugin::Signature` | 名称与申请说明须创建前定稿，创建成功不等于已生效；输入绑定、输出与生效边界见[注册 PAI 业务签名](knowledge://clouds/aliyun/products/pai/register-pai-signature.md)。 |
| 需要新的交互式建模环境，并由资源栈管理实例生命周期 | `ALIYUN::PaiDswApi::Instance` | 创建前确定规格、镜像与实例名三项必填输入，工作空间归属不允许更新；网络、数据集、标签等按业务需要选配，见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)。 |
| 为 DSW 开发机选择工作空间内可见性 | `ALIYUN::PaiDswApi::Instance` 的可选属性 `Accessibility` | 按工作空间内协作范围选择（`PUBLIC`/`PRIVATE`）；两值语义、误选后果、默认值未知与更新边界见[选择 PAI-DSW 工作空间内可见性](knowledge://clouds/aliyun/products/pai/choose-dsw-visibility.md)。 |
| 已持有实例 ID，只需把只读信息引入当前栈 | `DATASOURCE::PaiDswApi::Instance` | 只读查询，不创建、修改或删除实例；唯一必填输入是 `InstanceId`，见[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)。 |
| 旧栈要把只读查询目标改绑到另一台栈外 DSW 实例 | `DATASOURCE::PaiDswApi::Instance` 的 `InstanceId` 与 `RefreshOptions` | 两项输入均允许更新，但只切换只读查询目标与刷新策略，不迁移、改写或保护实例；改绑前确认实例仍由栈外维护，改绑后核对 `InstanceId`、`EcsSpec`、`ImageUrl`、`WorkspaceId` 与目标一致，见[跨栈复用已有 PAI-DSW 实例并改绑查询目标](knowledge://clouds/aliyun/products/pai/reuse-existing-dsw-instance-across-stacks.md)。 |
| 在 DSW、Designer、DLC、EAS 之间选择业务入口 | 先做产品能力选型 | DSW 实例不能替代可视化建模、分布式训练或在线部署，见[选择 PAI 建模与部署能力](knowledge://clouds/aliyun/products/pai/pai-capabilities.md)。 |

## 关键约束

- 创建与只读分工、点名交付范围分别见[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)与[选择 PAI 建模与部署能力](knowledge://clouds/aliyun/products/pai/pai-capabilities.md)：不为查询新建实例，不据场景开场白或业务名词追加未点名资源及其输入。
- 字段事实以对应专题已核实结论为准，运行时取值由调用方提供或查官方资料；专题未覆盖、摘录截断或来源冲突时按[核对 PAI-DSW 资源定义与取值](knowledge://clouds/aliyun/products/pai/verify-dsw-resource-schema.md)的查询顺序处理。schema 核对与文档阅读不能证明库存、权限、配额或部署结果，未确认时保持未知。

## 相关 Wiki

- [阿里云产品导航](knowledge://clouds/aliyun/products/index.md)
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
- [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)
