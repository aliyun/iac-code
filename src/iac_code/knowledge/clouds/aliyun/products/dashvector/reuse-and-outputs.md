# 复用已有 DashVector 集群与引用输出

返回主入口：[向量检索服务 DashVector](knowledge://clouds/aliyun/products/dashvector/dashvector.md)。

## 复用已有集群

- 同一账户中不允许两个相同的 `ClusterName` 同时存在（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)）；新建前先确认名称不与已有集群冲突。
- `IgnoreExisting`（boolean，可选）控制集群已存在时的处理：取 `False` 时 ROS 执行唯一性检查，同名集群已存在则报错。默认值与取 `True` 时的完整行为以[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-dashvector-cluster)或 `GetResourceType` 返回为准，启用前先核实，不凭猜测写入。
- 仅在需要容忍同名集群已存在的场景启用该属性；普通新建不主动补齐。
- 官方 schema 未提供直接导入或引用非本栈已有集群的属性；跨栈复用的接入方式以官方文档为准，不臆造引用字段。

## 输出与下游引用

- `Fn::GetAtt` 只能取主入口「关键约束」列出的合法输出属性：实例 ID 写法 `{"Fn::GetAtt": ["<资源逻辑ID>", "InstanceId"]}`，应用接入地址用 `Endpoint`；`Status` 等不在官方输出列表中的属性名不得使用。
- `Fn::GetAtt` 第一个元素必须是已声明资源的逻辑 ID；参数与伪参数只能作为 `Ref` 的目标，不能出现在 `Fn::GetAtt` 第一个元素位置，两个函数的合法目标集合不得混用。
- 资源级 `Ref` 的返回值与 `Endpoint` 的语义细节以 `GetResourceType` 或官方资源文档为准，需要时确认后再使用。

新建集群的属性约束、按环境条件创建，以及输出与资源绑定同一条件的做法，见[创建 DashVector 集群](knowledge://clouds/aliyun/products/dashvector/create-cluster.md)。
