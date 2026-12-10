# 文件存储 NAS

文件存储 NAS（Apsara File Storage NAS）是面向 ECS、E-HPC、容器服务等计算节点的共享文件存储服务，兼容 POSIX 文件接口，适合多客户端共享访问、弹性扩展与业务系统上云迁移，官方说明见 [什么是文件存储 NAS](https://help.aliyun.com/zh/nas/product-overview/what-is-nas)。用 ROS 编排 NAS 时，建议按“先查可用区，再建文件系统，然后配置网络与访问权限，最后按需管理文件集”的顺序决策；本页保留选型入口与关键边界，字段细节见同目录专题页。

## 资源能力地图

- `DATASOURCE::NAS::Zones`：按 `FileSystemType` 查询地域内 NAS 可用区，不创建云资源；`ZoneIds` 可直接输出可用区 ID 列表，用于展示、选型或后续引用。查询输入、输出与局部模板写法见 [NAS 可用区查询](knowledge://clouds/aliyun/products/nas/nas-zone-query.md)。
- `ALIYUN::NAS::FileSystem`：文件系统本体，决定文件系统类型、协议、存储类型与计费；返回 `FileSystemId`，详见 [NAS 文件系统与挂载点](knowledge://clouds/aliyun/products/nas/nas-filesystem-mounttarget.md)。
- `ALIYUN::NAS::MountTarget`：挂载点，把文件系统、权限组与 VPC 网络关联起来；返回 `MountTargetDomain`，详见同上专题。
- `ALIYUN::NAS::AccessGroup` 与 `ALIYUN::NAS::AccessRule`：分别承担权限容器与客户端授权规则，返回 `AccessGroupName` 与 `AccessRuleId`，详见 [NAS 访问权限](knowledge://clouds/aliyun/products/nas/nas-access-control.md)。
- `ALIYUN::NAS::Fileset`：已有文件系统下的目录级管理单元，典型用于 CPFS；返回 `FsetId` 等属性，详见 [NAS 文件集](knowledge://clouds/aliyun/products/nas/nas-fileset.md)。
- `ALIYUN::NAS::DataFlow`：在既有文件系统（官方示例为 CPFS）与同地域 OSS 存储桶之间配置数据流动；复用既有文件系统与文件集（`FsetId`），只声明本资源，吞吐须小于文件系统 IO 带宽；返回 `DataFlowId`、`FileSystemId`。前置条件、字段约束与局部写法见 [NAS 数据流动](knowledge://clouds/aliyun/products/nas/nas-dataflow.md)。
- 关联链：可用区查询结果影响文件系统与交换机选择；`MountTarget` 引用 `FileSystemId` 与 `AccessGroupName`；`AccessRule` 引用 `AccessGroupName`；`Fileset` 引用 `FileSystemId`，但不替代挂载点；`DataFlow` 引用 `FileSystemId` 与 `FsetId`。

## 可用区查询（`DATASOURCE::NAS::Zones`）

- 何时查询：创建文件系统前确认目标类型在地域内的可用区，或把查询结果输出给调用方展示、供后续选型引用。数据源只读取查询时刻的地域支持与账号可见结果，不创建 NAS 资源，也不能证明库存、配额或部署结果。
- 输入与输出对应：`Properties.FileSystemType` 是查询输入条件，由调用方参数传入；`ZoneIds` 返回可用区 ID 列表，适合展示和后续引用；`Zones` 返回更完整的可用区详情。默认值、完整取值与字段约束以 [官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-zones) 为准。
- 查询顺序与重试判断：先确定目标地域与 `FileSystemType`，再查询；结果为空或缺少目标可用区时，先核对查询条件、目标地域与账号权限，修正输入或更换目标后再查询。相同输入的反复查询不能替代上述核对，也不要把一次结果固化成静态白名单。
- 局部模板写法：`PrimaryFileSystemType` 为无默认值的 String 参数，由调用方提供；`Fn::GetAtt` 的两个元素依次指向数据源逻辑 ID `Primary` 与输出属性 `ZoneIds`。若任务改用其他逻辑 ID、参数名或输出名，以任务指定为准。

```json
{
  "Parameters": {
    "PrimaryFileSystemType": {
      "Type": "String"
    }
  },
  "Resources": {
    "Primary": {
      "Type": "DATASOURCE::NAS::Zones",
      "Properties": {
        "FileSystemType": {
          "Ref": "PrimaryFileSystemType"
        }
      }
    }
  },
  "Outputs": {
    "PrimaryResult": {
      "Value": {
        "Fn::GetAtt": ["Primary", "ZoneIds"]
      }
    }
  }
}
```

- 静态校验要点：核对 `FileSystemType` 位于资源 `Properties` 下并引用已声明参数；`Fn::GetAtt` 的资源目标与属性名正确；输出 `PrimaryResult` 已声明。需要可用区详情时把 `ZoneIds` 换成 `Zones`。需求要求按环境条件启用查询时，用 `Fn::Equals` 声明条件，第一个操作数引用环境参数，第二个为对应环境值；数据源与输出定义上写同一个 `Condition`。字段约束、空结果排查、刷新策略与条件表达式详见 [NAS 可用区查询](knowledge://clouds/aliyun/products/nas/nas-zone-query.md)。

## 核心选型与操作判断

- 工具选择：仅查询可用区时使用 `DATASOURCE::NAS::Zones`；需要创建或变更文件系统、挂载点、权限、文件集、数据流动时改用对应 `ALIYUN::NAS::*` 类型。数据源输出本身不创建 NAS 资源。
- 新建完整链路时，先用 `DATASOURCE::NAS::Zones` 确认目标文件系统类型在地域内的可用区，再创建 `FileSystem`、`AccessGroup`、`AccessRule` 与 `MountTarget`。可用区与存储类型支持随地域和时间变化，不要把某次查询结果固化为静态白名单。
- `FileSystem` 的类型（常见如 `standard`、`extreme`、`cpfs`）会改变其他属性的有效性与必填性；不要把通用型的协议、存储类型或计费组合沿用到极速型或 CPFS。
- VPC 挂载的网络、权限组与可用区边界见 [NAS 文件系统与挂载点](knowledge://clouds/aliyun/products/nas/nas-filesystem-mounttarget.md) 与 [NAS 访问权限](knowledge://clouds/aliyun/products/nas/nas-access-control.md)；选择交换机时同时考虑客户端可达路径。
- 给已有文件系统新增或收紧访问时，只声明权限组、权限规则，必要时加挂载点；不需要重建 `FileSystem`。复用栈外资源时，用无默认值的 String 参数经 `Ref` 传入。
- 在已有文件系统下创建文件集时，只声明 `ALIYUN::NAS::Fileset`；它依附于文件系统，不承担网络接入或访问授权，客户端仍通过 `MountTarget` 访问。
- 文件系统默认挂载点预配与显式挂载点的取舍见 [NAS 文件系统与挂载点](knowledge://clouds/aliyun/products/nas/nas-filesystem-mounttarget.md)。
- 数据源查询只反映查询时刻的地域支持与账号可见结果；模板静态校验只证明结构与引用正确，不证明云端可用区、库存、配额或部署结果。

## 模板表达要点

- 同栈子资源用 `Fn::GetAtt` 取父资源返回属性，例如挂载点取文件系统的 `FileSystemId`，规则与挂载点取权限组的 `AccessGroupName`；栈外已有资源经参数 `Ref` 传入。数据源返回值同样用 `Fn::GetAtt` 引用，示例见“可用区查询”一节。
- 只填写需求明确要求、必填或条件必填的属性；可选能力（如描述、标签、默认挂载点、数据源刷新策略）仅在需求启用时写入。字段约束与局部示例见各专题页。

## 官方资料

- 文件存储 NAS 产品入口：https://help.aliyun.com/zh/nas/
- 什么是文件存储 NAS：https://help.aliyun.com/zh/nas/product-overview/what-is-nas
- `DATASOURCE::NAS::Zones`：https://help.aliyun.com/zh/ros/developer-reference/datasource-nas-zones
- `ALIYUN::NAS::FileSystem`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-filesystem
- `ALIYUN::NAS::MountTarget`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-mounttarget
- `ALIYUN::NAS::AccessGroup`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-accessgroup
- `ALIYUN::NAS::AccessRule`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-accessrule
- `ALIYUN::NAS::Fileset`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-fileset
- `ALIYUN::NAS::DataFlow`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-nas-dataflow
- 官方 ROS 模板示例：https://github.com/aliyun/ros-templates/blob/master/resources/nas/nas.yml
