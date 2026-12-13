# 应用 Pod 的算力与工作负载声明

本页覆盖 `ALIYUN::ACS::ApplicationPod` 的工作负载类型、算力与 QoS、GPU 与磁盘扩展，以及它与集群的关系。依据 [ALIYUN::ACS::ApplicationPod 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-acs-applicationpod)。

## 工作负载类型与副本

- `Kind` 必填，枚举区分大小写、逐字匹配：一次性任务用 `Job`，定时任务用 `CronJob`，长期无状态服务用 `Deployment`，有状态服务用 `StatefulSet`。
- `Replicas`（number）仅对 `Deployment`/`StatefulSet` 适用；`Job`/`CronJob` 不写副本数。先定 `Kind` 再决定要不要 `Replicas`。

## 算力、QoS 与镜像

- `ComputeClass` 必填，枚举 `general-purpose`（通用型）/`performance`（性能型）/`gpu`（GPU 型），按负载特征选择。注意与 Cluster 的同名属性语义不同：那边可选且仅用于 `ZoneIds` 查询，这边必填且决定算力类别，不可混用。
- `ComputeQos` 必填，枚举 `default`/`best-effort`，按业务对算力保障的要求选择。
- `CpuCoreNumber` 必填，类型是 string（引用参数对应 `Type: String`）；`Memory` 必填，类型是 number、单位 GB（引用参数对应 `Type: Number`）。二者类型不同，不得互换或混用参数类型。
- `Image` 必填，容器镜像地址。
- `ZoneId` 可选，指定应用 Pod 的可用区。

## GPU 场景

- 仅在使用 GPU（如 `ComputeClass` 为 `gpu`）时填写：`GpuCoreNumber`（number，GPU 核数）、`GpuModelSeries`（string，型号系列）、`GpuType`（string，官方默认 `nvidia.com/gpu`，属可选默认值，不主动补齐）。
- 非 GPU 场景不写这些字段。

## 磁盘扩展

- 启用 `DiskConfig`（对象）时必须成对提供 `Properties.DiskConfig.DiskCategory`（字符串）与 `Properties.DiskConfig.Size`（数值，单位 MB）；ESSD 可另填 `PerformanceLevel`（字符串，例如 `PL2`）。
- 单位陷阱：`Memory` 以 GB 计，`DiskConfig.Size` 以 MB 计，换算后再填。

## 与集群的关系及输出

- 当前 schema 没有集群绑定属性；同栈声明时用资源级 `DependsOn` 只能等待集群就绪，不能指定目标集群。需要面向指定集群部署 Kubernetes 工作负载时，先确认支持该集群的交付方式与资源（例如使用集群输出的 kubeconfig），不要把 `DependsOn` 当作集群绑定。
- `GetResourceType` 返回空的 Attributes：没有已文档化输出。要把 `Ref` 用作输出，先确认该资源主标识符的语义；需要集群 ID 时对 `ALIYUN::ACS::Cluster` 用 `Fn::GetAtt` 取 `ClusterId`，输出清单见[集群规格与运维选项](knowledge://clouds/aliyun/products/acs/cluster-operations.md)。
