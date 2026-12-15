# 人工智能平台 PAI

人工智能平台 PAI（Platform of Artificial Intelligence）是阿里云一站式 AI 研发平台，覆盖模型开发、训练与部署，官方概览列出五个核心模块：Model Gallery（封装 DLC 与 EAS，零代码训练部署开源大模型）、DSW 交互式建模、Designer 可视化建模、DLC 分布式训练和 EAS 在线部署（[什么是人工智能平台 PAI](https://help.aliyun.com/zh/pai/product-overview/what-is-machine-learning-platform-for-ai)）。本入口聚焦 DSW 实例及其工作空间依赖的 ROS 资源；模块选择见[选择 PAI 建模与部署能力](knowledge://clouds/aliyun/products/pai/pai-capabilities.md)。

## 核心选型

| 业务目标 | 采用 | 判断要点 |
| --- | --- | --- |
| 零代码快速训练并部署开源大模型 | Model Gallery（封装 DLC 与 EAS） | 不必先新建 DSW 实例再自行串联训练与部署；判别条件与 Model Gallery 的 ROS 覆盖边界见[选择 PAI 建模与部署能力](knowledge://clouds/aliyun/products/pai/pai-capabilities.md)。 |
| 需要云端 IDE（Notebook/VSCode）交互式开发调试，由资源栈管理实例生命周期 | `ALIYUN::PaiDswApi::Instance` | 创建 DSW 实例；必填输入、工作空间/网络/数据集依赖、输出与配置排查见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)；企业标签键值排查见[配置与排查 PAI-DSW 实例标签](knowledge://clouds/aliyun/products/pai/troubleshoot-dsw-instance-labels.md)。 |
| 已持有实例 ID，只需把只读信息引入当前栈 | `DATASOURCE::PaiDswApi::Instance` | 只读查询，不创建、修改或重启实例；唯一必填输入 `InstanceId`，参数声明范围、刷新策略与输出边界见[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)。 |
| 需要实例归属的 PAI 工作空间 | `ALIYUN::PAI::Workspace` 或复用已有工作空间 | 实例经 `WorkspaceId` 归属工作空间；同栈创建还是传入已有 ID 按生命周期所有权判断，必填字段见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)。 |

## 关键约束

- **保存环境后的运行状态（仅创建资源）**：保存环境不等于实例继续运行，`SaveImage` 决定保存后是否关闭实例；取值选择与意外关闭排查见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)。
- **资源逻辑 ID 与引用一致性**：资源逻辑 ID 以调用方明确指定为准，不要以类型末段替代；`Fn::GetAtt`/`Ref` 目标与条件挂载的核对见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)。
- **读取与核对路径**：只读查询＝本入口＋[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)；新建＝本入口＋[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)，标签问题再加[配置与排查 PAI-DSW 实例标签](knowledge://clouds/aliyun/products/pai/troubleshoot-dsw-instance-labels.md)。专题已核实的必填性、类型、取值与输出直接采用，不预读[核对 PAI-DSW 资源定义与取值](knowledge://clouds/aliyun/products/pai/verify-dsw-resource-schema.md)、不为确认同一字段重复检索或外查；仅未覆盖、冲突或需运行时取值时进入核对页，官方页临时失败时用已覆盖专题结论继续。

## 相关 Wiki

- [阿里云产品导航](knowledge://clouds/aliyun/products/index.md)
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：条件部署、资源引用、常用函数
- [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：参数化、AssociationProperty、Label
