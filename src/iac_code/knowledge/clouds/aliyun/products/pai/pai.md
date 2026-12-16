# 人工智能平台 PAI

人工智能平台 PAI（Platform of Artificial Intelligence）是阿里云一站式 AI 研发平台，覆盖模型开发、训练与部署：DSW 提供云端 IDE（Notebook/VSCode）交互式建模，DLC 提交分布式或单机训练作业（无需手动购买机器和配置环境，使用方式与本地训练脚本一致），Designer 拖拽式可视化建模，EAS 在线部署，Model Gallery 封装 DLC 与 EAS 零代码训练部署开源大模型（[什么是人工智能平台 PAI](https://help.aliyun.com/zh/pai/product-overview/what-is-machine-learning-platform-for-ai)）。本入口聚焦 DSW 实例及其工作空间依赖的 ROS 资源。

## 核心选型

| 业务目标 | 采用 | 判断要点 |
| --- | --- | --- |
| 零代码快速训练并部署开源大模型 | Model Gallery（封装 DLC 与 EAS） | 不必先新建 DSW 实例再自行串联训练与部署；判别与 ROS 覆盖边界见[选择 PAI 建模与部署能力](knowledge://clouds/aliyun/products/pai/pai-capabilities.md)。 |
| 已有本地训练脚本，只需提交单机或分布式训练任务，不需要 Notebook/VSCode 交互式调试 | DLC 训练作业，不新建 DSW 实例 | 按是否需要交互式开发调试判别，不按单机/分布式判别；无需交互式调试的单机训练同样走 DLC。该判别在选型阶段结束，不进入创建字段或资源定义核对，细则见[选择 PAI 建模与部署能力](knowledge://clouds/aliyun/products/pai/pai-capabilities.md)。 |
| 需要云端 IDE（Notebook/VSCode）交互式开发调试，由资源栈管理实例生命周期 | `ALIYUN::PaiDswApi::Instance` | 创建 DSW 实例并由本栈拥有其生命周期；必填输入、工作空间/网络/数据集依赖、输出与配置排查见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)；企业标签键值排查见[配置与排查 PAI-DSW 实例标签](knowledge://clouds/aliyun/products/pai/troubleshoot-dsw-instance-labels.md)。 |
| 已持有实例 ID，只需把只读信息引入当前栈 | `DATASOURCE::PaiDswApi::Instance` | 只读查询单个已有实例，不创建、修改或重启实例；唯一必填输入 `InstanceId`，参数声明范围、刷新策略与输出边界见[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)。 |
| 需要实例归属的 PAI 工作空间 | `ALIYUN::PAI::Workspace` 或复用已有工作空间 | 工作空间是实例归属与可见性的作用范围，实例经 `WorkspaceId` 关联；同栈创建还是传入已有 ID 按生命周期所有权判断，必填字段见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)。 |
| 为 DSW 实例选择计费方式（创建或复用） | 按负载时长与稳定性判别，不默认按量 | 长期稳定负载选包年包月更省，短期或不确定负载（测试、突发、初期项目）选按量，两者适用模块均含 DSW；适用条件、资源包边界与复用核对见[选择 PAI-DSW 实例计费方式](knowledge://clouds/aliyun/products/pai/choose-dsw-instance-billing.md)。 |

## 查阅路径（按决策先后）

1. **已点名资源类型与创建/只读语义**：选型已完成，按上表直达对应专题，专题已覆盖即读完写模板、不追加查阅。只读查询＝本入口＋[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)，两页即完整查阅清单；新建或配置 DSW＝本入口＋[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)；标签问题再加[配置与排查 PAI-DSW 实例标签](knowledge://clouds/aliyun/products/pai/troubleshoot-dsw-instance-labels.md)；工作空间复用或同栈创建见创建专题；模块未定时才读[选择 PAI 建模与部署能力](knowledge://clouds/aliyun/products/pai/pai-capabilities.md)；计费方式未定时才读[选择 PAI-DSW 实例计费方式](knowledge://clouds/aliyun/products/pai/choose-dsw-instance-billing.md)。本入口链接即本组页面完整清单，`knowledge://` 不是文件系统路径：不用 `glob`/`list_files` 枚举目录，也不用全库 `grep` 确认页面、类型拼写或是否存在。调用方只给产品名与资源末段时，完整 ROS 类型串逐字取上表创建/只读两行，不猜大小写或拼写变体，也不为确认拼写检索。
2. **未点名资源或模块**：先在上表按是否需要 Notebook/VSCode 交互式开发调试判别。已有本地训练脚本、仅提交单机或分布式训练且无需交互式调试时走 DLC，不新建 DSW，也不进入创建字段或资源定义核对；确认需要交互式调试后才进入创建专题。
3. **专题已覆盖的字段直接采用**：必填集合、类型、取值约束与输出集合不再复核，不预读[核对 PAI-DSW 资源定义与取值](knowledge://clouds/aliyun/products/pai/verify-dsw-resource-schema.md)、不调用 `GetResourceType`、不抓官方资源页确认同一结论。调用方给出的参数命名、类型、元数据规则与点名的逻辑 ID、参数名、输出名、字段清单直接执行，不为同一结论再读通用参数规范页、全库检索或跨产品翻示例。读取通用 ROS 语法页、加载模板技能、翻查技能包目录或其流程/策略生成参考，都不构成核对产品字段或确认模板骨架的理由；仅当通用语法本身未被调用方要求与专题覆盖时才按需读取通用页。
4. **仅未覆盖、冲突或运行时取值**才进入核对页，按其顺序选择官方资源页/`GetResourceType`、产品文档或运行时查询；不为同一结论并行检索与抓取。官方页临时失败时，已覆盖字段用专题结论继续，不重复失败请求。

## 关键约束

- **团队共享工作空间中的 DSW 可见性（仅创建资源）**：可见性以实例关联的工作空间为范围，`PRIVATE` 仅本人与该工作空间管理员可见，`PUBLIC` 为该工作空间所有用户可见、不是工作空间外公开访问；仅请管理员协助调试时保持 `PRIVATE`。取值与生效条件见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)。
- **创建与只读靠类型前缀区分**：`ALIYUN::PaiDswApi::Instance` 创建并由本栈管理实例，`DATASOURCE::PaiDswApi::Instance` 只读查询已有实例；类型末段相同，语义靠 `ALIYUN::`/`DATASOURCE::` 前缀区分，必填输入与可用输出集合也不同，差异见[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)。
- **保存环境后的运行状态（仅创建资源）**：保存环境不等于实例继续运行，`SaveImage` 决定保存后是否关闭实例；取值选择与意外关闭排查见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)。
- **逻辑 ID 与引用一致性**：调用方以「名称A 对应 某产品的某资源」点名资源时，名称A 即资源逻辑 ID；逻辑 ID、输出名与引用目标以调用方明确指定为准，逐字采用，未点名时才自拟。`Instance` 只是类型末段，不是逻辑 ID 或属性名，实例 ID 的属性名是 `InstanceId`。输出、条件挂载与引用边界见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)与[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)。

## 相关 Wiki

- [阿里云产品导航](knowledge://clouds/aliyun/products/index.md)
- [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：条件部署、资源引用、常用函数（按需：仅通用语法未被调用方要求与专题覆盖时读取）
- [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：参数化、AssociationProperty、Label（按需：调用方点名参数元数据或需要通用参数语法时读取；不用于复核本组专题已覆盖的字段声明）
