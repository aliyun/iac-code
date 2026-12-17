# ECS CPU 与实例规格

| 对象 | 已核实事实 |
|------|------------|
| `g8i/c8i/r8i` | 第四代或第五代 Intel Xeon 可扩展处理器（Sapphire Rapids / Emerald Rapids），具体型号按 API 核实 |
| `g9i/c9i/r9i` | Intel Xeon 6；ECS 的“9 代”不是“第九代至强”，也不是酷睿 |
| `r9i` | Granite Rapids，不是 Sapphire Rapids 或 Emerald Rapids |
| `ecs.r9i.xlarge` | 4 vCPU、32 GiB；8 vCPU、64 GiB 对应 `ecs.r9i.2xlarge` |

依据：[Intel 实例代际](https://help.aliyun.com/zh/ecs/intel-instance-specifications-and-operating-system-compatibility)、[r9i 规格表](https://help.aliyun.com/zh/ecs/user-guide/memory-optimized-instance-families-1)。

## 指定处理器的选型

查询 [DescribeInstanceTypes](https://help.aliyun.com/zh/ecs/developer-reference/api-ecs-2014-05-26-describeinstancetypes) 时，按 `NextToken` 读取后续页，用 `InstanceTypeId` 合并规格。`CpuCoreCount` 是 vCPU 数，`MemorySize` 单位为 GiB。未指定核数就保留不同核数的候选。

`DescribeInstanceTypes` 的 `PhysicalProcessorModel` 是处理器型号。型号为空时保留为待核实项，混合处理器池仅部分型号符合时不能保证匹配。库存、镜像和处理器结论相互独立。

- 处理器过滤支持模糊匹配，复查[规格族的处理器与平台说明](https://help.aliyun.com/en/ecs/user-guide/memory-optimized-instance-families-1)。所有可分配型号都符合时才确定匹配，全部不符时排除。代际未经官方核实时原样引用型号。
- 分别记录[地域库存](knowledge://clouds/aliyun/products/ecs/availability.md)、目标镜像兼容性和处理器证据。保留已确认的事实，只把缺少证据的项标为未知。概览与详情保持一致，未查全时不能断言唯一。

需要将多台实例纳入同一个高性能计算集群时，查阅 [HPC 集群的创建与复用](knowledge://clouds/aliyun/products/ecs/hpc-cluster.md)。
