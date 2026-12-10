# 大数据开发治理平台 DataWorks 产品入口

DataWorks 是阿里云一站式智能大数据开发治理平台，面向数据仓库、数据湖、湖仓一体与 Data+AI 场景，提供数据集成、大数据与 AI 一体化开发、数据分析以及主动式数据资产治理。官方介绍称其适配 MaxCompute、E-MapReduce、Hologres、Flink、AnalyticDB、StarRocks、PAI 等数十种大数据和 AI 计算服务；以上为常见示例，完整能力见[什么是 DataWorks](https://help.aliyun.com/zh/dataworks/user-guide/what-is-dataworks)与[DataWorks 产品文档](https://help.aliyun.com/zh/dataworks/)。

本入口覆盖 ROS 资源 `ALIYUN::DataWorks::Project`（工作空间）与 `ALIYUN::DataWorks::Route`（网络路由）。其他 DataWorks ROS 类型不在本入口范围内；字段约束以官方资源定义为准，不要按 API/SDK 参数名推断 ROS 层级。平台能力与引擎边界见[DataWorks 平台能力与选型](knowledge://clouds/aliyun/products/dataworks/product-capabilities.md)。

## 核心选型

- 创建或管理工作空间时使用 `ALIYUN::DataWorks::Project`；命名、工作空间模式、权限、资源组与标签判断见[创建 DataWorks 工作空间](knowledge://clouds/aliyun/products/dataworks/create-workspace.md)。
- 为 DataWorks 网络资源配置目的路由时使用 `ALIYUN::DataWorks::Route`；网络来源、字段更新与输出选择见[创建 DataWorks 网络路由](knowledge://clouds/aliyun/products/dataworks/create-network-route.md)。
- 已核对的 Project 与 Route schema 未显示直接属性关联：不要为 Route 虚构 `ProjectId`，也不要把 Project 的 `Id` 或 `ProjectId` 输出当作 `NetworkId`。同一模板声明两者时，各自满足必填属性即可；只有存在真实顺序需求且资源引用不足以表达时才考虑显式依赖。

## 操作判断

- 同栈创建适用于希望由当前栈统一管理生命周期的资源；复用已有资源时，把外部已确认的 ID 作为参数传入，不在本栈重建。
- 按条件创建或跳过资源时，条件与读取该资源属性的输出保持一致；通用条件写法见[ROS 原生模板规范](knowledge://clouds/aliyun/products/ros/ros-template.md)。
- 输出标识前先确认当前 schema 与下游 ID 语义；具体差异见工作空间与路由专题。
- 官方摘录只给出部分取值或枚举时，将其视为常见示例，不当作完整白名单；未覆盖字段、版本差异或来源冲突，查询当前官方资源 schema。

## 共享导航

- [ROS 原生模板规范](knowledge://clouds/aliyun/products/ros/ros-template.md)
- [ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)
- [阿里云产品索引](knowledge://clouds/aliyun/products/index.md)

## 官方资料

- [DataWorks 产品文档](https://help.aliyun.com/zh/dataworks/)
- [什么是 DataWorks](https://help.aliyun.com/zh/dataworks/user-guide/what-is-dataworks)
- [`ALIYUN::DataWorks::Project` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-project)
- [`ALIYUN::DataWorks::Route` 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dataworks-route)
