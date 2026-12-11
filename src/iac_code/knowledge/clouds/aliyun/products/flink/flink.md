# 实时计算Flink版

实时计算Flink版（Alibaba Cloud Realtime Compute for Apache Flink，Powered by Ververica）是阿里云基于 Apache Flink 构建的一站式实时大数据分析平台，面向端到端亚秒级实时分析与连续数据处理，并可通过标准 SQL 降低实时作业开发门槛（[产品概述](https://help.aliyun.com/zh/flink/realtime-flink/product-overview/what-is-alibaba-cloud-realtime-compute-for-apache-flink)）。ROS 编排中，`ALIYUN::Flink::Instance` 创建实例/工作空间，`ALIYUN::Flink::Namespace` 在实例内创建项目空间。

## 核心选型

- 需要新的实时计算工作空间，并希望由同一模板管理网络、存储、付费与实例命名时，声明 `ALIYUN::Flink::Instance`。
- 已有 Flink 实例，只需要按业务或项目划分空间时，只声明 `ALIYUN::Flink::Namespace`，用其 `InstanceId` 绑定既有实例，不要重复创建 Instance。
- 依赖方向固定为先 Instance 后 Namespace；在未确定实例来源前，不要先编排项目空间。
- 复用已有 VPC、vSwitch、可用区、OSS Bucket 或 Flink 实例时，由调用方提供显式 ID/名称；同栈创建时，通过资源属性引用已声明资源并体现创建顺序。
- 付费模式选择会影响条件必填输入：包年包月需要同时处理订购周期与资源规格，按量付费没有同类条件要求。

## 关键约束速查

- Instance 的必填决策集中在 OSS 存储、付费模式、实例命名、VPC/vSwitch/可用区；`VSwitchIds` 是列表，`Bucket` 是 OSS Bucket 名称而不是 URL。字段细节见[创建实时计算Flink实例](knowledge://clouds/aliyun/products/flink/flink-instance-provisioning.md)。
- 包年包月会引入 `Duration` 与 `ResourceSpec` 条件必填；`Duration` 与 `PricingCycle` 的组合边界未在离线摘录中完整展开，使用前查官方 schema。
- `InstanceName` 与 `Namespace` 是不同资源上的不同属性，但都受小写字母开头的命名模式限制；完整 pattern 与易错边界见对应专题。
- Namespace 必须绑定已有或同栈创建的 Flink 实例；复用实例与同栈创建的写法见[在Flink实例中创建项目空间](knowledge://clouds/aliyun/products/flink/flink-namespace-provisioning.md)。
- `Fn::GetAtt` 属性按资源类型归属，不要用 API/SDK 响应字段推断 ROS 输出属性；可用输出清单见对应专题。
- 本入口与专题未覆盖的字段、嵌套结构、枚举或版本差异，按[核对字段约束与未知边界](knowledge://clouds/aliyun/products/flink/flink-schema-lookup.md)处理，不要把摘录中的部分取值当作完整白名单。

## 按需专题

- [创建实时计算Flink实例](knowledge://clouds/aliyun/products/flink/flink-instance-provisioning.md)：何时创建实例、网络/存储依赖、包年包月条件、命名与输出。
- [在Flink实例中创建项目空间](knowledge://clouds/aliyun/products/flink/flink-namespace-provisioning.md)：何时创建 Namespace、复用实例与同栈创建的依赖写法、命名与输出。
- [核对字段约束与未知边界](knowledge://clouds/aliyun/products/flink/flink-schema-lookup.md)：schema 与产品文档的分工、未知字段处理和证据边界。
- [ROS 模板实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：通用资源引用、条件部署与依赖写法。
- [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：参数元数据与展示位置。
- [OSS Bucket 参考](knowledge://clouds/aliyun/products/oss/oss.md)：同栈创建 `ALIYUN::OSS::Bucket` 时查阅。

## 官方来源

- 产品指南：<https://help.aliyun.com/zh/flink/>
- 产品概述：<https://help.aliyun.com/zh/flink/realtime-flink/product-overview/what-is-alibaba-cloud-realtime-compute-for-apache-flink>
- `ALIYUN::Flink::Instance` schema：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-flink-instance#concept-603a770>
- `ALIYUN::Flink::Namespace` schema：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-flink-namespace#concept-a20e593>
