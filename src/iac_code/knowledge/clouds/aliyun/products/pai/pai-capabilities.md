# 选择 PAI 建模与部署能力

## 何时采用

- **Model Gallery**：目标是零代码快速训练和部署开源大模型时采用。官方说明它封装了 PAI-DLC 与 PAI-EAS，把开源大模型的训练与部署封装为零代码操作；操作按[Model Gallery 快速入门](https://help.aliyun.com/zh/pai/product-overview/model-gallery-quick-start)执行，前提是用主账号开通 PAI、选择地域并一键授权、创建工作空间。快速入门给出的路径是：在 Model Gallery 中搜索目标开源模型，直接部署为在线服务，或发起 SFT/LoRA 微调训练（训练数据可来自 OSS），部署后在服务详情页获取调用地址与 Token；不再使用的服务停止或删除以免持续计费。Token 属凭据，不写入模板正文或栈输出。
- **DSW**：需要云端 IDE 开发环境（熟悉 Notebook 或 VSCode）交互式开发、调试和迭代模型，并希望实例承载规格、镜像、数据集、环境变量与访问入口时采用。ROS 中对应 `ALIYUN::PaiDswApi::Instance`；创建与配置判断见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)。
- **Designer**：需要以拖拽组件和可视化流程编排建模实验（内置 140+ 算法组件的低代码建模）时采用，不要为这类需求创建 DSW 实例。
- **DLC**：已有本地脚本，只提交单机或分布式训练任务时选 DLC，无需手动购机或配置环境。需要交互式调试时用 DSW 开发，再用 DLC 训练。
- **EAS**：需要把已训练好的模型发布为在线推理服务时采用，部署服务与创建 DSW 实例属于不同业务阶段。

使用 Model Gallery 前，先确认能搜到目标模型。若搜不到或需自行编写训练、推理代码，按开发、训练和部署阶段选择 DSW、DLC 和 EAS。见[什么是人工智能平台 PAI](https://help.aliyun.com/zh/pai/product-overview/what-is-machine-learning-platform-for-ai)。

## DSW 实例与只读查询的边界

- 让 ROS 创建并管理新的 DSW 实例时，使用 `ALIYUN::PaiDswApi::Instance`。
- 实例已存在，只需要把实例 ID、名称、规格、镜像、工作空间等只读信息引入当前栈时，使用 `DATASOURCE::PaiDswApi::Instance`，详见[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)。
- 不要为了查询属性而新建实例，也不要用数据源替代实例交付；访问地址类输出只存在于创建资源。

选择 DSW 后，先确定计算规格、镜像与实例名，再按业务决定是否指定工作空间、接入用户 VPC、挂载数据集、设置环境变量、标签或可见性。工作空间管理对应 `ALIYUN::PAI::Workspace`（[工作空间资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pai-workspace)），与 DSW 实例通过 `WorkspaceId` 关联，也是 Model Gallery 快速入门的前提之一；创建判断见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)。涉及 Designer、DLC、EAS 或其他 PAI 资源时，先查[PAI 官方文档](https://help.aliyun.com/zh/pai/)与对应 ROS 资源定义，不要从 DSW 实例字段推断其他资源结构。

## 模板支持范围

本组页面覆盖 DSW 创建（`ALIYUN::PaiDswApi::Instance`）、只读查询（`DATASOURCE::PaiDswApi::Instance`）与工作空间（`ALIYUN::PAI::Workspace`）。Model Gallery、DLC 训练作业是否有对应 ROS 资源类型尚未核实：产品概述与快速入门证明的是能力与操作路径，不证明 ROS 类型存在。需要模板化时先查[ROS 资源类型索引](https://help.aliyun.com/zh/ros/developer-reference/list-of-resource-types-by-service)与目标资源官方 schema/`GetResourceType`，未确认前不杜撰类型，也不从 DSW 实例的 `EcsSpec`、`ImageUrl` 等字段推断其训练或部署配置。

产品定位与核心能力来源：[什么是人工智能平台 PAI](https://help.aliyun.com/zh/pai/product-overview/what-is-machine-learning-platform-for-ai)；Model Gallery 的封装关系、零代码定位与操作前提见[Model Gallery 快速入门](https://help.aliyun.com/zh/pai/product-overview/model-gallery-quick-start)。DSW 资源字段以[ALIYUN::PaiDswApi::Instance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paidswapi-instance)与[DATASOURCE::PaiDswApi::Instance](https://help.aliyun.com/zh/ros/developer-reference/datasource-paidswapi-instance)官方资源页为准。
