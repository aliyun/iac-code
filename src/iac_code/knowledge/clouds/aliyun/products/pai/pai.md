# 人工智能平台 PAI

人工智能平台 PAI（Platform of Artificial Intelligence）是阿里云面向企业客户和开发者的一站式 AI 研发平台，覆盖模型开发、训练与部署；官方概览列出 DSW 交互式建模、Designer 拖拽式可视化建模、DLC 分布式训练和 EAS 模型在线部署（[什么是人工智能平台 PAI](https://help.aliyun.com/zh/pai/product-overview/what-is-machine-learning-platform-for-ai)）。本入口只给选型结论与导航，覆盖已整理的工作空间、成员、DSW 实例与签名注册资源；未展开的能力不代表不存在。

## 核心选型

按业务目标或故障现象打开对应专题，一次只读需要的那一篇。专题标注“已核实”的字段已对照官方资源页，可直接作为 schema 依据，不必为确认这些字段再抓取官方页面或加读其他专题。栈外已有对象要入栈、变更或改绑时，先读对应迁移／复用专题的判别顺序，再决定是否提交。

| 业务目标 | 采用 | 判断要点 |
| --- | --- | --- |
| 由本栈创建 DSW 所属的 PAI 工作空间 | `ALIYUN::PAI::Workspace` | 工作空间是成员登记与 DSW 实例归属的协作单元；按生命周期所有权选择复用已有还是同栈创建，创建前定稿项与字段约束见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)。 |
| 把用户加入 PAI 工作空间，或排查加入后仍看不到 DSW 开发机 | `ALIYUN::PAI::Member` | 用于添加用户到工作空间，不是只读查询。先判别登记对象：创建者已自动成为负责人，不靠再登记取得；受邀 RAM 用户先核对官方成员名单，未登记才登记完整角色列表，见[判别 PAI 工作空间成员登记对象](knowledge://clouds/aliyun/products/pai/identify-workspace-member-registration-targets.md)。登记成功不等于 DSW 可见或授权，排查见[排查成员加入后看不到 DSW 开发机](knowledge://clouds/aliyun/products/pai/troubleshoot-member-dsw-visibility.md)。 |
| 栈外已有成员要改由资源栈维护角色 | `ALIYUN::PAI::Member` | 先核对完整角色基线并判别所有权，再定稿角色变更；接管、角色覆盖与删栈后果未核实，不把新建登记当作迁移完成，也不承诺保护既有成员，见[迁移已有 PAI 工作空间成员到资源栈](knowledge://clouds/aliyun/products/pai/migrate-existing-workspace-member-to-stack.md)。 |
| 首次注册业务签名，并由资源栈留存注册结果 | `ALIYUN::PAIPlugin::Signature` | 新建/配置资源，不是只读查询；`Name` 与 `Description` 均不允许更新，须创建前定稿，创建成功不等于已生效。该业务在栈外或控制台已有注册时，先按下一行分流判别，不要直接新建。必填性、输入绑定、输出与生效边界见[注册 PAI 业务签名](knowledge://clouds/aliyun/products/pai/register-pai-signature.md)。 |
| 既有签名要变更内容，或把栈外已有注册纳入资源栈 | `ALIYUN::PAIPlugin::Signature` | 提交前先读[注册 PAI 业务签名](knowledge://clouds/aliyun/products/pai/register-pai-signature.md)的“操作分流”，按首次注册／既有内容变更／既有注册迁移判别后再提交；重新声明只是提交注册请求，不等于接管或变更既有注册，接管、变更路径与删栈保护未核实，不承诺。 |
| 需要新的交互式建模环境，并由资源栈管理实例生命周期 | `ALIYUN::PaiDswApi::Instance` | 创建前定稿规格、镜像与实例名三项必填输入，工作空间归属不允许更新；网络、数据集、标签等按需选配，见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)。 |
| 为 DSW 开发机选择工作空间内可见性 | `ALIYUN::PaiDswApi::Instance` 的可选属性 `Accessibility` | 按工作空间内协作范围选择 `PUBLIC`/`PRIVATE`，不是公网开放开关；两值语义、误选后果、默认值未知与更新边界见[选择 PAI-DSW 工作空间内可见性](knowledge://clouds/aliyun/products/pai/choose-dsw-visibility.md)。 |
| 已持有实例 ID，只需把只读信息引入当前栈 | `DATASOURCE::PaiDswApi::Instance` | 只读查询，不创建、修改或删除实例；唯一必填输入是 `InstanceId`，见[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)。 |
| 旧栈要把只读查询目标改绑到另一台栈外 DSW 实例 | `DATASOURCE::PaiDswApi::Instance` 的 `InstanceId` 与 `RefreshOptions` | 两项输入均允许更新，但只切换只读查询目标与刷新策略，不迁移、改写或保护实例；改绑前确认实例仍由栈外维护，改绑后按专题逐项核对查询输出，见[跨栈复用已有 PAI-DSW 实例并改绑查询目标](knowledge://clouds/aliyun/products/pai/reuse-existing-dsw-instance-across-stacks.md)。 |
| 在 DSW、Designer、DLC、EAS 之间选择业务入口 | 先做产品能力选型 | DSW 实例不能替代可视化建模、分布式训练或在线部署，见[选择 PAI 建模与部署能力](knowledge://clouds/aliyun/products/pai/pai-capabilities.md)。 |

## 关键约束

- 创建与只读分工、点名交付范围见[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)与[选择 PAI 建模与部署能力](knowledge://clouds/aliyun/products/pai/pai-capabilities.md)：不为查询新建实例，不据场景开场白或业务名词追加未点名资源及其输入。
- 运行时取值由调用方提供或查官方资料；专题未覆盖、摘录截断或来源冲突时按[核对 PAI-DSW 资源定义与取值](knowledge://clouds/aliyun/products/pai/verify-dsw-resource-schema.md)的查询顺序处理。schema 核对与文档阅读不能证明库存、权限、配额或部署结果，未确认时保持未知。

## 相关 Wiki

- [阿里云产品导航](knowledge://clouds/aliyun/products/index.md)
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
- [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)
