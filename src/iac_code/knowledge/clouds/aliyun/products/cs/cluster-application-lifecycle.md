# ACK 应用清单与删栈范围

## 先核对清单和创建方式

- 删栈时，逐个比对 `ALIYUN::CS::ClusterApplication` 的 `YamlContent` 与集群实际对象的类型、命名空间和名称。以下规则假设集群保留、应用资源正常删除，且 `Stage: All`。选 `Stage: Delete` 时，ROS 只在删除阶段应用清单，不能用它表示反向删除清单中的对象。
- `CreationMode: Normal` 只新建对象，同名已存在会报错。删栈时 ROS 会尝试删除清单中新建的对象。`Apply` 模式下新建的也会删除，更新的已有对象会保留，不能假定自动恢复旧内容。

## 再查运行时创建和外部复用的对象

- 清单只声明 Job 时，Job 内的程序调用 API 创建的 Secret 不会因 Job 被删除而自动清理。检查有效的 `metadata.ownerReferences`、级联删除方式或显式清理步骤。仅有相同标签、名称前缀或创建者不足以证明从属关系。
- 对可能残留的对象，先核实是否由本应用新建、是否仍被使用。确认专用且不再需要后才按名称单独清理。仅挂载或引用的已有 Secret、独立提交的工作负载等应保留，不能据其仍在运行推断删栈失败。

## 最后检查命名空间

- `DefaultNamespaceDeletion` 控制是否删除 `DefaultNamespace` 指定的命名空间。即使设为 true，ROS 也不会借此删除 `default`、`kube-node-lease`、`kube-public`、`kube-system`、`arms-prom`。
- 删除自建命名空间会连带清除其中的命名空间级对象，包括清单以外的对象。只有确认整个命名空间专用且允许全部清空时才考虑删除。共享命名空间按对象核对，避免误删其他应用。

参考 [ROS ClusterApplication](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cs-clusterapplication)、[Kubernetes 垃圾回收](https://kubernetes.io/zh-cn/docs/concepts/architecture/garbage-collection/)和[删除命名空间](https://kubernetes.io/zh-cn/docs/tasks/administer-cluster/namespaces/#deleting-a-namespace)。
