# EAIS 产品能力与选型

本页用于判断 EAIS 是否适合业务、哪些能力属于产品定位、哪些边界不能直接映射到 ROS 属性。实例创建与查询的具体操作分别见[创建 EAIS 实例](knowledge://clouds/aliyun/products/eais/create-instance.md)与[查询 EAIS 实例](knowledge://clouds/aliyun/products/eais/query-instance.md)。

## 何时评估

- 推理负载需要弹性附加 GPU 等加速资源，并希望按需优化资源利用率与成本时评估 EAIS；其他负载形态是否适用，以[官方产品介绍](https://help.aliyun.com/zh/eais/product-overview/what-is-eais)的适用场景为准。
- CPU 侧已由 ECS 承载、加速需求随时间或环境变化时，EAIS 的 CPU/GPU 解耦模型比长期占用固定整机 GPU 更符合弹性目标。
- 业务需要固定整机 GPU 规格、长期生产承诺，或客户端与加速资源生命周期由其他产品统一管理时，先核对当前官方支持、可用地域与替代方案，再决定是否采用。

## 产品能力与边界

- **CPU/GPU 解耦与附加**：EAIS 可把 GPU 等加速资源附加到 ECS 客户端实例，组合业务需要的 GPU 实例规格。该描述是产品能力，不等于两个已核实 ROS 类型必然暴露绑定输入属性。
- **客户端绑定**：已核实的 `ALIYUN::EAIS::Instance` 输入属性中没有客户端实例 ID 或绑定字段。`ClientInstanceId`、`ClientInstanceName`、`ClientInstanceType` 是输出字段，可反映关联客户端信息，但输出存在不代表模板已配置绑定。需要管理绑定时，先查 [ALIYUN::EAIS::Instance Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-eais-instance) 或官方操作文档，不得凭输出字段名、API 名称或 SDK 参数推断 ROS 属性层级。
- **Notebook 能力**：是否使用带 Notebook 的创建路径由 `CreateWithNotebook` 决定；取值、创建调用与配置位置见[创建 EAIS 实例](knowledge://clouds/aliyun/products/eais/create-instance.md)。`JupyterUrl` 的输出引用边界见[查询 EAIS 实例](knowledge://clouds/aliyun/products/eais/query-instance.md)。

## 容易踩的坑

- 不要把 `CreateEai` / `CreateEaiJupyter` 的 API 参数名当作 ROS 属性；ROS 属性层级以资源 Schema 为准。
- 不要凭产品“附加到 ECS”的描述虚构绑定字段，也不要因 `Client*` 输出存在而认为绑定已配置。
- 不要把 EAIS 规格关联到 `ALIYUN::ECS::Instance::InstanceType` 或套用 ECS 规格名。
- 本页摘要不是当前完整产品目录；长期选型前按主入口提示核对官方状态、地域与规格。

## 官方资料

- 产品概述：<https://help.aliyun.com/zh/eais/product-overview/what-is-eais>
- 产品文档入口（标注停止维护）：<https://help.aliyun.com/zh/eais/>
- `ALIYUN::EAIS::Instance` Schema：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-eais-instance>
