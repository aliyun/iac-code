# 选择 PAI 建模与部署能力

[返回人工智能平台 PAI 主入口](knowledge://clouds/aliyun/products/pai/pai.md)

选择 PAI 资源前先确认业务阶段。官方概览将 PAI 定位为覆盖模型开发、训练和部署的一站式平台，并列出 DSW、Designer、DLC、EAS 等核心能力；这是产品能力划分，不是 ROS 已收录类型的完整清单。

## 何时采用

- **DSW**：需要在交互式建模环境中开发、调试和迭代模型，并希望实例承载规格、镜像、数据集、环境变量与访问入口时采用。ROS 中对应 `ALIYUN::PaiDswApi::Instance`；创建与配置判断见[创建与配置 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/create-dsw-instance.md)。
- **Designer**：需要以拖拽组件和可视化流程编排建模实验时采用，不要为这类需求创建 DSW 实例。
- **DLC**：需要发起分布式训练作业时采用，不要把交互式建模实例当作训练集群或训练作业的替代。
- **EAS**：需要把模型发布为在线服务时采用，部署服务与创建 DSW 实例属于不同业务阶段。

## DSW 实例与只读查询的边界

- 让 ROS 创建并管理新的 DSW 实例时，使用 `ALIYUN::PaiDswApi::Instance`。
- 实例已存在，只需要把实例 ID、名称、规格、镜像、工作空间等只读信息引入当前栈时，使用 `DATASOURCE::PaiDswApi::Instance`，详见[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)。
- 不要为了查询属性而新建实例，也不要用数据源替代实例交付；访问地址类输出只存在于创建资源。

资源类型以调用方明确指定的产品与资源模式（创建或只读查询）为准。调用方已点名目标资源时，点名映射即完整交付清单；描述业务场景的开场白由被点名资源满足，不据此追加第二个资源。场景描述中的业务名词只是背景，不暗示需要其他产品的资源类型；调用方已指定资源时，不要在其之外追加资源，也不要为场景名词另查其他产品的 schema。同一业务名词（如各类“流水线”“管道”）可能在多个产品下都有同名资源；需要在多个产品之间猜测映射，本身就说明该名词只是背景，不是资源点名。不要为把场景名词解析成产品而全库检索该名词或逐个阅读其他产品专题，检索不到也不构成挑选最相近产品补资源的依据。请求若限定只用所需字段、不另加，该限定同样覆盖资源数量与其输入参数：未被点名的资源及其必填输入参数都不应出现。此约束适用于调用方已点名资源的情形；未点名而需按场景选型时，仍按上文业务阶段选择能力入口。

选择 DSW 后，先确定计算规格、镜像与实例名，再按业务决定是否指定工作空间、接入用户 VPC、挂载数据集、设置环境变量、标签或可见性；可见性按协作范围判别，见[选择 PAI-DSW 工作空间内可见性](knowledge://clouds/aliyun/products/pai/choose-dsw-visibility.md)。本组页面当前覆盖 DSW 创建、查询资源与工作空间归属选择；涉及 Designer、DLC、EAS、工作空间的其他管理能力或 PAI 其他资源时，先查[PAI 官方文档](https://help.aliyun.com/zh/pai/)与对应 ROS 资源定义，不要从 DSW 实例字段推断其他资源结构。

## 容易踩的坑

- 把“PAI 平台”与“DSW 实例资源”等同：DSW 只是交互式建模入口，不能覆盖可视化编排、分布式训练和在线部署。
- 把“PAI 支持”误读为“当前 ROS 类型支持”：某个模块是否有对应 ROS 资源，必须核对官方资源目录或目标资源 schema。
- 为读取已有实例信息而创建实例：这会引入不必要的资源生命周期，也无法用数据源的只读语义表达复用意图。
- 把场景开场白当成追加资源的指令：调用方已点名资源时，为场景名词猜测产品归属并另加其他产品资源及其输入参数，会引入未要求的资源与参数。
- 混用创建资源与数据源输出：完整差异见[查询已有 PAI-DSW 实例](knowledge://clouds/aliyun/products/pai/query-existing-dsw-instance.md)。

产品定位与核心能力来源：[什么是人工智能平台 PAI](https://help.aliyun.com/zh/pai/product-overview/what-is-machine-learning-platform-for-ai)。DSW 资源字段以[ALIYUN::PaiDswApi::Instance](https://help.aliyun.com/zh/ros/developer-reference/aliyun-paidswapi-instance)与[DATASOURCE::PaiDswApi::Instance](https://help.aliyun.com/zh/ros/developer-reference/datasource-paidswapi-instance)官方资源页为准。
