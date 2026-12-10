# 创建与查询云盘异步复制对

返回[块存储 EBS 产品入口](knowledge://clouds/aliyun/products/ebs/ebs.md)。本专题说明 `ALIYUN::EBS::DiskReplicaPair` 与 `DATASOURCE::EBS::DiskReplicaPair` 的依赖、配置和查询判断。

## 何时创建，何时只查询

- 需要由当前栈声明并管理新的主盘到备盘异步复制关系时，使用 `ALIYUN::EBS::DiskReplicaPair`；它管理复制关系，不负责创建云盘。
- 只需读取一个已有复制对的属性时，使用 `DATASOURCE::EBS::DiskReplicaPair`，提供 `Properties.ReplicaPairId`，不要为了读取属性而重复声明托管资源。
- 只需同栈新建复制对的输出时，直接使用托管资源的 `Fn::GetAtt`。确需声明同栈数据源时，可将其 `ReplicaPairId` 设为 `{"Fn::GetAtt": ["<复制对逻辑ID>", "ReplicaPairId"]}`；这是局部表达式，不是完整模板。

## 创建前依赖什么

[复制对资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ebs-diskreplicapair#concept-0ab3310)要求的五项站点与云盘标识都是 `Properties` 的直接子属性。即使同地域复制，也不能省略 `DestinationRegionId`；`DestinationRegionId` 与 `DestinationZoneId` 描述不同层级，不能互换或互相补位。

- **复用已有云盘**：由调用方传入主备盘 ID。模板不会因此验证盘的状态、规格兼容性、权限或库存。
- **同栈创建云盘**：仍需单独声明云盘资源。先按该资源的 schema 确认 `Ref` 或所选输出确实返回盘 ID，再利用属性引用形成依赖；没有属性引用而只需控制顺序时，按 ROS 规则使用 `DependsOn`，不能让顺序声明替代属性或前提校验。

根据[云盘容灾概述](https://help.aliyun.com/zh/ecs/user-guide/overview-8/)，还需核对以下产品前提：

1. 主盘须为 ESSD 或 ESSD AutoPL 云盘；备盘与主盘的类型、性能级别和容量均相同。一块云盘只能创建一个异步复制关系。
2. 主备盘的加密状态须一致，加密盘只能复制到加密盘。仅填写两个盘 ID 不能证明加密及其他权限前提已满足。
3. 启动异步复制后，备盘处于只读状态；删除、初始化、扩容、变更类型等操作受产品限制。受 RPO 影响，主备盘在同一时间点创建的快照不保证数据一致。执行这些操作前应按产品指南核对完整限制，不能把 ROS 声明成功当作同步或切换成功。

## 复制策略、付费与标签

- **复制参数**：`Bandwidth` 的单位为 Kbps，官方 `GetResourceType` 摘要列出的 `AllowedValues` 为 `10240`、`20480`、`51200`、`102400`，其中 `10240 Kbps` 等于 `10 Mbps`。`RPO` 的单位为秒，摘要说明当前仅支持 `900`，与产品指南所述固定 15 分钟的 RPO 一致。不要把某个模板选用的单一带宽或 RPO 值当成全部可选值。
- **付费方式**：`PaymentType` 的官方取值为 `PrePay`（包年包月）和 `PostPay`（按量付费）。`PeriodUnit` 仅支持 `Month`，默认值为 `Month`；`Period` 的官方摘要取值为 `1`、`2`、`3`、`6`、`12`、`24`、`36`、`60`。资料中的条件说明可能出现 `ChargeType = PrePay`，但 ROS 属性列表使用的是 `PaymentType`，网页又将 `Period` 标为可选；预付费场景应同时规划购买时长，并通过当前 `GetResourceType` 核对是否条件必填，不要向 `Properties` 添加 `ChargeType`。
- **名称与描述**：`DiskReplicaPairName`、`Description` 的字符规则以[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ebs-diskreplicapair#concept-0ab3310)和当前 schema 为准；摘要只给出部分规则时，不得补全为校验白名单。
- **标签与归类**：`Tags` 位于 `Properties.Tags`，最多 20 项。每项 `Key` 必填、长度为 1～128 个字符，`Value` 可选、长度为 0～128 个字符；二者均不能以 `aliyun` 或 `acs:` 开头，也不能包含 `http://` 或 `https://`。`ResourceGroupId` 用于资源组归类，其他属性按官方资源定义使用。

## 查询刷新与输出判断

`DATASOURCE::EBS::DiskReplicaPair` 的 `ReplicaPairId` 是必填输入。可选 `RefreshOptions` 控制栈更新时的数据源刷新，已知取值为 `Always`、`Never`；`Never` 表示栈更新时不刷新数据源。默认值及 `Always` 的完整语义若会影响更新判断，应查[官方数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-ebs-diskreplicapair)或当前 schema，不要根据名称猜测，也不要把该属性用于控制复制本身。

两类资源的官方 `Fn::GetAtt` 输出集合一致：

`Bandwidth`、`CreateTime`、`Description`、`DestinationDiskId`、`DestinationRegionId`、`DestinationZoneId`、`DiskId`、`DiskReplicaPairName`、`PaymentType`、`RPO`、`ReplicaPairId`、`ResourceGroupId`、`SourceZoneId`、`Tags`。

`DiskId` 返回主盘 ID，`DestinationDiskId` 返回备盘 ID，`ReplicaPairId` 返回复制对 ID，`CreateTime` 是单位为秒的时间戳。对托管资源，`ReplicaPairId` 和 `CreateTime` 只是输出而非输入；对数据源，`ReplicaPairId` 同时是必填输入和输出。属性名区分大小写，且 `Fn::GetAtt` 的目标是已声明资源；需要以 `Ref` 直接取得资源标识时，先查当前 schema 确认返回值，不与 `Fn::GetAtt` 混用。
