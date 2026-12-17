# 查询既有集群的节点池

返回主入口：[容器服务 Kubernetes 版（CS / ACK）](knowledge://clouds/aliyun/products/cs/cs.md)。

## 何时采用

- 只需获取既有集群的节点池 ID 或节点池详情、不改动它们时，用 `DATASOURCE::CS::ClusterNodePools`。数据源是只读查询，不创建、修改或删除节点池。
- 新建节点池用 `ALIYUN::CS::ClusterNodePool`：见[托管集群与节点池配置](knowledge://clouds/aliyun/products/cs/managed-cluster-nodepool.md)，不要用数据源替代创建。
- 仅在部分环境需要查询时，可用 ROS `Conditions` 控制数据源是否参与部署：条件用 `Fn::Equals` 基于参数判断，数据源与引用它的输出使用同一个 `Condition`，避免输出引用未部署的资源。条件与函数的通用写法见 [ROS 模板最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)（缺页时以 ROS 官方文档为准）。

## 依赖与配置

官方资源定义：[DATASOURCE::CS::ClusterNodePools](https://help.aliyun.com/zh/ros/developer-reference/datasource-cs-clusternodepools#concept-c5298c7)。

- `ClusterId`（String，必填）：目标集群 ID，按场景二选一：
  - 复用既有集群：`Ref` 引用调用方提供的集群 ID 参数；模板不新建集群、VPC、交换机等资源，也不硬编码集群 ID。
  - 同栈创建集群后查询：`Fn::GetAtt` 取本模板已声明集群资源的 `ClusterId`（如 [ASK 集群](knowledge://clouds/aliyun/products/cs/ask-cluster.md)的输出）。即使集群同栈创建，`ClusterId` 也要显式引用，不能省略。
- `RefreshOptions`（String，可选）：栈更新时数据源的刷新策略，官方 schema `AllowedValues` 为 `Always`、`Never`，不要臆造其他取值。
  - `Never` 表示栈更新时不刷新数据源结果（官方摘录）；`Always` 的精确语义与默认值摘录未完整给出，以官方定义为准。
  - 希望栈更新时重新获取节点池状态，选 `Always`；希望保持已有查询结果稳定，选 `Never`。落值前核对官方定义中的默认行为。
- 节点池的配置字段（规格、磁盘、数量等）不属于数据源；需要变更节点池配置时使用节点池资源。

## 输出与引用

- `NodePoolIds`：节点池 ID 列表；`NodePools`：节点池详情列表。用 `Fn::GetAtt` 获取，内部嵌套结构与字段以官方资源定义为准，不凭名称推断层级。
- 最短局部片段（占位符）：

```json
{"Fn::GetAtt": ["<节点池数据源逻辑ID>", "NodePoolIds"]}
```

- `Fn::GetAtt` 只能取本模板已声明资源（含数据源）的属性；引用规则与选择器见[引用既有资源与参数选择器](knowledge://clouds/aliyun/products/cs/existing-resource-reference.md)。

## 易错边界

- 类型是 `DATASOURCE::CS::ClusterNodePools`（查询），不是 `ALIYUN::CS::ClusterNodePool`（创建），两者属性与输出完全不同，不可混用。
- `ClusterId` 必填；确认 `Ref`/`Fn::GetAtt` 目标是已声明的参数或资源，引用未声明目标会导致校验失败。
- 查询结果反映查询/刷新时点的状态，不代表部署后的实时状态；离线模板校验不验证集群是否存在、账号权限或节点池清单。
- 数据源刷新不改变节点池本身；不要期望修改数据源属性对节点池生效。
