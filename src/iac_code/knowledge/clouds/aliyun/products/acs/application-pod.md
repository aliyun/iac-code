# 部署应用 Pod

返回[容器计算服务 ACS 产品入口](knowledge://clouds/aliyun/products/acs/acs.md)。本页整理 `ALIYUN::ACS::ApplicationPod` 的条件与可选属性、单位陷阱和同栈依赖写法；必填六项与输出边界见产品入口，属性全集见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-acs-applicationpod)。

## 条件与可选属性

- GPU 字段仅在使用 GPU（如 `ComputeClass` 为 `gpu`）时填写：`GpuCoreNumber`（number）、`GpuModelSeries`（string）、`GpuType`（string，官方默认 `nvidia.com/gpu`，属可选默认值，不主动补齐）。
- `DiskConfig`：启用磁盘时必须提供 `DiskConfig.DiskCategory`（string）与 `DiskConfig.Size`（number，单位 MB）；ESSD 可另填 `DiskConfig.PerformanceLevel`（string，常见示例 `PL2`，完整取值见官方定义）。
- `ZoneId`（string）：应用 Pod 的可用区 ID，可选。

## 单位陷阱

`Memory` 以 GB 计（number），`DiskConfig.Size` 以 MB 计（number），两者单位不同，不得混用；`CpuCoreNumber` 的 string 类型陷阱见产品入口。

## 同栈依赖写法

两类资源同栈声明且需要明确创建顺序时，在 ApplicationPod 上声明资源级 `DependsOn`，最短局部片段（占位符）：

```json
{"DependsOn": "<集群逻辑ID>"}
```

`DependsOn` 只能约束创建顺序、不能指定目标集群（schema 无集群绑定属性），边界判断见产品入口的资源关系章节。
