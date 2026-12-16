# 复用已有 DashVector 集群与引用边界

返回主入口：[向量检索服务 DashVector](knowledge://clouds/aliyun/products/dashvector/dashvector.md)。已有集群的名称、`ClusterType` 与 `ReplicaCount` 已满足要求，且不需要本栈管理其生命周期时，优先复用，避免重复创建造成同名冲突或资源浪费。需要新建时见[随栈创建 DashVector 集群](knowledge://clouds/aliyun/products/dashvector/create-cluster.md)。已有集群配置不再满足要求、需变更规格或副本数时，见[集群配置迁移与既有资源保护](knowledge://clouds/aliyun/products/dashvector/migrate-cluster.md)。

## 栈外实例标识与连接地址来源

复用栈外集群时，`InstanceId`（实例标识）、`Endpoint`（访问地址）等取值由既有栈的输出、调用方或外部记录提供，不要臆造本栈资源引用。只有本栈声明了 `ALIYUN::DashVector::Cluster` 时，才能用 `Fn::GetAtt` 从该资源取输出。

## IgnoreExisting：同名集群处理

- `IgnoreExisting` 为可选 boolean。官方属性表标注取 `true` 为「忽略」、`false` 为「不忽略」；取 `False` 时 ROS 执行唯一性检查，同名集群已存在则报错。
- 「忽略」的具体行为（是否跳过创建、输出如何取值）与默认值官方文档未说明，使用前先查[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)或 ROS `GetResourceType`，不臆造语义。
- 不要把该属性理解为导入、查询或修改既有集群的通用机制。

## 条件创建

条件创建属于通用 ROS 编排，不是 DashVector 产品级限制；若输出引用该集群，输出与资源应绑定同一条件，避免引用未创建资源。条件、函数与嵌套栈语法见 [ROS 模板通用指南](knowledge://clouds/aliyun/products/ros/ros-template.md)。

## 输出与引用边界

依据[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)：

- `Fn::GetAtt` 对本资源可取的官方输出属性为 `ClusterName`、`Endpoint`、`InstanceId`：实例标识用 `InstanceId`，访问地址用 `Endpoint`，名称用 `ClusterName`。`Status` 等不在官方输出列表中的属性不得使用。写法为 `{"Fn::GetAtt": ["<资源逻辑ID>", "<属性名>"]}`。
- 三个官方输出语义不同，不能互相替代：`InstanceId` 是实例 ID，`Endpoint` 是集群访问地址，`ClusterName` 返回实例名称（与必填属性 `ClusterName` 同名同义）。需要「实例的 ID」时只能取 `InstanceId`；取 `ClusterName` 得到的是名称、取 `Endpoint` 得到的是地址，都不能用作实例标识。名称输出与名称输入同名，尤其容易误以为回读名称就等于读到了资源返回的实例标识。
- `Fn::GetAtt` 第一个元素必须是已声明资源的逻辑 ID；参数与伪参数不能作为被取属性的资源目标。
- 资源级 `Ref` 的返回值语义未在当前证据中确认；需要引用集群时优先使用 `Fn::GetAtt`，必要时经 ROS `GetResourceType` 或官方文档核实后再用 `Ref`。
- 当前官方证据只覆盖创建型 `ALIYUN::DashVector::Cluster`，可用输出即上述三项；是否存在只读查询型资源及其返回属性未确认，需要时查 ROS 资源目录或 `GetResourceType`，不要把查询型资源或 OpenAPI 的返回字段当作本资源的输出。

## 易错边界

- 使用非官方输出属性，或把参数、伪参数当作 `Fn::GetAtt` 的资源目标。
- 把 `IgnoreExisting` 当作导入或接管既有集群的机制。
- 需要实例 ID 时用 `ClusterName` 或 `Endpoint` 输出代替 `InstanceId`（三者都是官方输出，但语义不可互换）。
- 复用栈外集群时臆造本栈资源引用或输出。
