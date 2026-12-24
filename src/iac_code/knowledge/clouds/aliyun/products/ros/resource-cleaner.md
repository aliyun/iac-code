# ROS 资源清理与批量释放

批量释放、按标签清理或跨地域删除存量资源时，优先评估 [`ALIYUN::ROS::ResourceCleaner`](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ros-resourcecleaner)。无需先将目标导入同一个栈。对已有栈或 Terraform 管理的资源，优先从原编排变更，避免状态漂移。

## 确定范围

- 通过 [GetFeatureDetails](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-getfeaturedetails) 核对清理器支持的类型、过滤条件和副作用。清理器使用 `服务:类型`，如 `ECS:Instance`、`VPC:EIP`，与创建资源的模板类型不同。
- 固定清单用 `Resources`，逐项给出 `RegionId`、`ResourceType`、`ResourceId`，最多 1000 项。按条件扫描用 `ResourceFilters`，可限定地域、资源类型、资源组、名称、ID 和标签。两者互斥。
- 按绑定对象、运行状态、计费方式等条件筛选时，先用产品只读接口分页查询，核实关联关系和保护状态，再按目标 ID 清理。未查到目标或无法精确筛选时暂停，不能放宽到整个资源类型。
- 例如批量释放弹性公网 IP（EIP），用 [DescribeEipAddresses](https://help.aliyun.com/zh/eip/developer-reference/api-vpc-2016-04-28-describeeipaddresses-eips) 核对绑定类型与实例 ID。清理 `VPC:EIP` 可自动解绑 ECS 再释放 EIP，清单填 EIP 的 `AllocationId`。提前确认公网中断、共享带宽等影响。只要求解绑或保留公网地址时，不能清理 EIP。

## 按 ID 列表参数扫描

同地域同类型的批量操作可将非空 `CommaDelimitedList` 参数直接传给 `ResourceIds`，每条规则最多 100 个 ID，无需循环展开。以下资源片段中，`TargetType` 是已确认的具体清理类型，`TargetIds` 是 ID 列表。

```yaml
Cleaner:
  Type: ALIYUN::ROS::ResourceCleaner
  Properties:
    Action: Scan
    Mode: Strict
    ResourceFilters:
      - Effect: Allow
        RegionIds: [!Ref ALIYUN::Region]
        ResourceTypePatterns: [!Ref TargetType]
        ResourceIds: !Ref TargetIds
        IncludeDeletionProtection: false
```

同一条规则内的条件同时生效。至少命中一条 `Allow` 才入选，`Deny` 优先。上例显式排除有删除保护的资源，直接指定 `Resources` 时需事先自行排除。

## 扫描、确认与执行

1. 创建时使用 `Action: Scan`，检查 `ScanErrors` 和 `ResourceDetails` 中的目标、依赖及不可删除原因。用户只咨询方案时不执行变更。
2. 明确确认后，在同一资源栈更新原清理器为 `Action: CleanUp`，保持扫描范围不变。范围变化先重新扫描，依赖实时状态的条件在执行前再次核实。不能直接用 `CleanUp` 创建。需要人工确认时避免 `Scan+CleanUp`，它会立即执行清理。
3. 逐项核对 `ResourceStatus` 和 `ResourceStatusReason`。默认 `Mode: Loose` 下栈成功仍可能有失败或跳过项，只对核实后的剩余目标重试。
