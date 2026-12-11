# 弹性加速计算实例 EAIS

EAIS（Elastic Accelerated Computing Instances）是阿里云提供的 IaaS 级弹性计算服务。官方产品定位是把 CPU 资源与 GPU 等加速资源解耦，并将加速资源灵活附加到 ECS 实例，组合业务需要的 GPU 实例规格，常用于推理场景的弹性使用，以提高资源利用率并降低成本（[什么是弹性加速计算实例 EAIS](https://help.aliyun.com/zh/eais/product-overview/what-is-eais)）。官方 EAIS 文档目录已标注“文档停止维护”；新建生产栈前，应先核对当前产品支持状态、可用地域与规格，不要把历史示例当作当前可用性结论（[EAIS 文档](https://help.aliyun.com/zh/eais/)）。

本入口覆盖 ROS 资源 `ALIYUN::EAIS::Instance` 与数据源 `DATASOURCE::EAIS::Instance`，用于资源声明、查询与输出引用；不代表账号权限、库存、部署或运行状态已验证。

## 核心选型

- CPU 侧已由 ECS 承载、GPU 加速需求随推理负载弹性变化，且希望减少为峰值长期占用整机 GPU 时，评估 EAIS。
- 需要由当前 ROS 堆栈创建并管理实例时使用 `ALIYUN::EAIS::Instance`；实例已存在且只需读取属性时使用只读的 `DATASOURCE::EAIS::Instance`，不要为了查询而重复创建。
- EAIS 规格体系独立于 ECS 规格；可用规格与地域先按官方资料核对，配置细节见[创建 EAIS 实例](knowledge://clouds/aliyun/products/eais/create-instance.md)。
- 是否需要 Notebook、如何复用或创建网络、可选属性何时启用，见[创建 EAIS 实例](knowledge://clouds/aliyun/products/eais/create-instance.md)。
- EAIS 与 ECS 客户端的协同和绑定边界见[EAIS 产品能力与选型](knowledge://clouds/aliyun/products/eais/product-capabilities.md)。

## 资源操作导航

| 操作 | ROS 类型 | 指南 |
|---|---|---|
| 创建并管理 EAIS 实例 | `ALIYUN::EAIS::Instance` | [创建 EAIS 实例](knowledge://clouds/aliyun/products/eais/create-instance.md) |
| 只读查询已有或同栈实例 | `DATASOURCE::EAIS::Instance` | [查询 EAIS 实例](knowledge://clouds/aliyun/products/eais/query-instance.md) |
| 判断产品能力与采用条件 | 产品级 | [EAIS 产品能力与选型](knowledge://clouds/aliyun/products/eais/product-capabilities.md) |

## 关键约束

- `ALIYUN::EAIS::Instance` 必填 `CreateWithNotebook`、`InstanceType`、`SecurityGroupId`、`VSwitchId`；`DATASOURCE::EAIS::Instance` 只读且必填 `InstanceId`。
- 官方摘要未覆盖的规格枚举、列表项结构、默认值或绑定输入不在本入口推断；部署前查对应官方资源 Schema。
- 本页约束只适用于上述两个 EAIS 资源类型，不据此改写其他资源。

## 通用参考

- [ROS 模板通用实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：条件部署、常用函数、Outputs。
- [ROS 参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：参数类型、元数据与取值约束。
- [产品知识导航](knowledge://clouds/aliyun/products/index.md)：产品归属不明时先查。

## 官方来源

- 产品概述：<https://help.aliyun.com/zh/eais/product-overview/what-is-eais>
- 产品文档入口（标注停止维护）：<https://help.aliyun.com/zh/eais/>
- `ALIYUN::EAIS::Instance` Schema：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-eais-instance>
- `DATASOURCE::EAIS::Instance` Schema：<https://help.aliyun.com/zh/ros/developer-reference/datasource-eais-instance>
