# 选择 PAI 建模与部署能力

[返回人工智能平台 PAI 主入口](knowledge://clouds/aliyun/products/pai/pai.md)

本页用于模块未定时的选型判别；入口已点名 ROS 类型或已判定模块时本页不是必读页，直接进对应资源专题。

选择 PAI 资源前先确认业务阶段。官方概览将 PAI 定位为覆盖模型开发、训练和部署的一站式平台，并列出五个核心功能模块：Model Gallery、DSW、Designer、DLC、EAS；这是产品能力划分，不是 ROS 已收录类型的完整清单。

## 何时采用

- **Model Gallery**：目标是零代码快速训练和部署开源大模型时采用。官方说明它封装了 PAI-DLC 与 PAI-EAS，把开源大模型的训练与部署封装为零代码操作；操作按[Model Gallery 快速入门](https://help.aliyun.com/zh/pai/product-overview/model-gallery-quick-start)执行，前提是用主账号开通 PAI、选择地域并一键授权、创建工作空间。快速入门给出的路径是：在 Model Gallery 中搜索目标开源模型，直接部署为在线服务，或发起 SFT/LoRA 微调训练（训练数据可来自 OSS），部署后在服务详情页获取调用地址与 Token；不再使用的服务停止或删除以免持续计费。Token 属凭据，不写入模板正文或栈输出。
- **DSW**：需要云端 IDE 开发环境（熟悉 Notebook 或 VSCode）交互式开发、调试和迭代模型，并希望实例承载规格、镜像、数据集、环境变量与访问入口时采用。ROS 中对应 `ALIYUN::PaiDswApi::Instance`；创建与配置判断见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)。
- **Designer**：需要以拖拽组件和可视化流程编排建模实验（内置 140+ 算法组件的低代码建模）时采用，不要为这类需求创建 DSW 实例。
- **DLC**：需要发起分布式或单机训练作业、且希望沿用本地训练脚本的使用方式时采用，不要把交互式建模实例当作训练集群或训练作业的替代；已有本地脚本时与 DSW 的判别见下文「新建 DSW 前的模块判别」。
- **EAS**：需要把已训练好的模型发布为在线推理服务时采用，部署服务与创建 DSW 实例属于不同业务阶段。

## 新建 DSW 前的模块判别

判别 DSW 与训练作业时，先按**是否需要 Notebook/VSCode 交互式开发调试**选择，而不是按单机/分布式选择；零代码训练部署、可视化建模和在线部署仍按业务阶段选择。官方概览说明 DSW 提供云端 IDE 开发环境（开发机），DLC 快速创建分布式或单机训练任务，无需手动购买机器和配置环境，使用方式与本地训练脚本一致（[什么是人工智能平台 PAI](https://help.aliyun.com/zh/pai/product-overview/what-is-machine-learning-platform-for-ai)）。按下列先后逐项判断：

1. **零代码快速训练并部署开源大模型**：指向 Model Gallery，由其封装的 DLC（训练）与 EAS（部署）承接流程，不必先新建 DSW 实例、再自行串联训练与部署；操作以[Model Gallery 快速入门](https://help.aliyun.com/zh/pai/product-overview/model-gallery-quick-start)为准。判别前先确认目标开源模型能在 Model Gallery 中检索到；检索不到，或需求包含自行编写训练/推理代码，该需求已不属于零代码路径，改按 DSW（开发调试）、DLC（训练作业）、EAS（在线部署）分工重新选择。
2. **已有本地训练脚本，只提交训练任务**：无论单机还是分布式，只要不需要 Notebook/VSCode 交互式开发调试，就选 DLC 训练作业，不新建 DSW 实例。无需交互式调试的单机训练同样走 DLC——不要因为任务只用一台机器就新建 DSW 开发机；训练规模不改变这一判别。该判别在模块选型阶段完成：判定走 DLC 后不进入 DSW 创建字段或资源定义核对。DLC 是产品训练路径，本组页面未核实其 ROS 类型，需要模板化时按下方「本组页面的 ROS 覆盖边界」核对，不从 DSW 实例字段推断训练作业配置。
3. **需要云端 IDE 交互式开发调试**：自行写代码并在 Notebook 或 VSCode 中开发调试模型时，才新建 DSW 实例，对应 `ALIYUN::PaiDswApi::Instance`；随后进入[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)核对规格、镜像、实例名与依赖。
4. **其他业务阶段**：只需要把已训练模型发布为在线服务选 EAS；需要拖拽组件和可视化流程编排建模选 Designer；两者都不以新建 DSW 实例为前提。

若同时需要交互式调试与提交训练任务，DSW 负责开发调试、DLC 负责训练作业，按阶段分工，不要用其中一方覆盖另一方。

## DSW 实例与只读查询的边界

- 让 ROS 创建并管理新的 DSW 实例时，使用 `ALIYUN::PaiDswApi::Instance`。
- 实例已存在，只需要把实例 ID、名称、规格、镜像、工作空间等只读信息引入当前栈时，使用 `DATASOURCE::PaiDswApi::Instance`，详见[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)。
- 不要为了查询属性而新建实例，也不要用数据源替代实例交付；访问地址类输出只存在于创建资源。

选择 DSW 后，先确定计算规格、镜像与实例名，再按业务决定是否指定工作空间、接入用户 VPC、挂载数据集、设置环境变量、标签或可见性。工作空间管理对应 `ALIYUN::PAI::Workspace`（[工作空间资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-pai-workspace)），与 DSW 实例通过 `WorkspaceId` 关联，也是 Model Gallery 快速入门的前提之一；创建判断见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)。涉及 Designer、DLC、EAS 或其他 PAI 资源时，先查[PAI 官方文档](https://help.aliyun.com/zh/pai/)与对应 ROS 资源定义，不要从 DSW 实例字段推断其他资源结构。

## 本组页面的 ROS 覆盖边界

本组页面当前覆盖 DSW 创建（`ALIYUN::PaiDswApi::Instance`）、只读查询（`DATASOURCE::PaiDswApi::Instance`）、工作空间（`ALIYUN::PAI::Workspace`）、成员（`ALIYUN::PAI::Member`）与签名注册/变更排查（`ALIYUN::PAIPlugin::Signature`，见[注册与变更 PAI 签名](knowledge://clouds/aliyun/products/pai/register-and-change-pai-signature.md)）。Model Gallery、DLC 训练作业是否有对应 ROS 资源类型尚未核实：产品概述与快速入门证明的是能力与操作路径，不证明 ROS 类型存在。需要模板化时先查[ROS 资源类型索引](https://help.aliyun.com/zh/ros/developer-reference/list-of-resource-types-by-service)与目标资源官方 schema/`GetResourceType`，未确认前不杜撰类型，也不从 DSW 实例的 `EcsSpec`、`ImageUrl` 等字段推断其训练或部署配置。

## 容易踩的坑

- 把“PAI 平台”与“DSW 实例资源”等同：DSW 只是云端 IDE 交互式建模入口，不能覆盖零代码训练部署、可视化编排、单机/分布式训练作业和在线部署。
- 以为零代码训练并部署开源大模型要先新建 DSW 实例：该目标由封装 DLC/EAS 的 Model Gallery 承接，先建实例只会多出一个需要单独管理生命周期的开发机。
- 按单机/分布式判别 DSW 与 DLC：判别轴是是否需要交互式开发调试。已有本地训练脚本、仅单机训练、无需交互式调试时新建 DSW 开发机，会多出绕路的开发机生命周期；该场景走 DLC 训练作业。
- 把“PAI 支持”误读为“当前 ROS 类型支持”：某个模块是否有对应 ROS 资源，必须核对官方资源目录或目标资源 schema。
- 为读取已有实例信息而创建实例：这会引入不必要的资源生命周期，也无法用数据源的只读语义表达复用意图。
- 混用创建资源与数据源输出：完整差异见[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)。

产品定位与核心能力来源：[什么是人工智能平台 PAI](https://help.aliyun.com/zh/pai/product-overview/what-is-machine-learning-platform-for-ai)；Model Gallery 的封装关系、零代码定位与操作前提见[Model Gallery 快速入门](https://help.aliyun.com/zh/pai/product-overview/model-gallery-quick-start)。DSW 资源字段以[ALIYUN::PaiDswApi::Instance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paidswapi-instance)与[DATASOURCE::PaiDswApi::Instance](https://help.aliyun.com/zh/ros/developer-reference/datasource-paidswapi-instance)官方资源页为准。
