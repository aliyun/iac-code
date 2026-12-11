# 选择与创建桌面套餐

本页对应 `ALIYUN::ECD::Bundle`，完整属性与输出见[官方资源 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ecd-bundle)。

## 何时新建、何时复用

- 套餐把「桌面规格 + 镜像 + 系统盘/数据盘」固化成可复用的桌面模板。环境中已有满足要求的套餐时，直接把 `BundleId` 提供给 `ALIYUN::ECD::Desktops`，不必在栈内重建；同栈新建适合需要沉淀新组合、或希望套餐与桌面同生命周期管理的场景。
- 查询现有套餐与当前支持的规格用 ECD 的 `DescribeBundles`，从返回的 `DesktopType` 取值，不要编造规格名（官方资源文档 `DesktopType` 说明）。
- Bundle 只定义套餐，不产生桌面，也不创建工作区或策略组；创建桌面须再声明 Desktops，见[创建与分配云桌面](knowledge://clouds/aliyun/products/ecd/desktop-provisioning.md)。
- 新建套餐必须同时确定 `DesktopType`、`ImageId`、`RootDiskSizeGib`、`UserDiskSizeGib` 四项必填输入（均位于 `Resources.<逻辑ID>.Properties` 下），缺一不可。`BundleName`、`Description` 只是命名与描述，不影响桌面行为，多套模板并存时便于识别与复用。

## 规格与镜像怎么定

- `DesktopType`（string）：桌面规格，须为当前支持的规格。规格与镜像必须匹配：普通镜像不能选择 GPU 规格，GPU 类型镜像只能选择 GPU 规格（官方资源文档原文）。
- `ImageId`（string）：镜像 ID，决定桌面操作系统与预装内容；可用镜像以官方文档与控制台为准。

## 磁盘配置决策

- `RootDiskSizeGib`（integer，单位 GiB）：可设置的系统盘大小与桌面规格相对应，官方未给出统一区间；按官方资源文档指向的《云电脑规格》说明或 ROS `GetResourceType` 核对，不要自造范围。
- `UserDiskSizeGib`（list，单位 GiB）：目前只能设置一个数据盘（schema `Length` 最大 1），须写成单元素列表；模板中设置的数据盘大小必须大于镜像中的数据盘大小，可选大小同样与规格相对应。列表项类型与取值范围在离线摘录中未完整给出，写入前经官方 schema 确认。
- `RootDiskPerformanceLevel` / `UserDiskPerformanceLevel`：仅当桌面规格设置为图形型或高主频时，才支持设置磁盘性能等级；schema `AllowedValues` 为 `PL0`、`PL1`、`PL2`、`PL3`，各等级差异参见官方资源文档指向的 ESSD 云盘说明。规格条件不满足时不要默认填写。

## 语言与参数承载

- `Language`：操作系统语言，官方注明目前只支持系统镜像；schema `AllowedValues` 为 `zh-CN`、`zh-HK`、`en-US`、`ja-JP`。
- 参数承载：string 字段用 String 参数；`RootDiskSizeGib` 用 Number 参数且取值须为整数；`UserDiskSizeGib` 用 Json 参数承载列表值并经 `Ref` 写入。integer/list 字段须传入对应类型的实际值，不能用字符串或标量替代列表。

## 同栈引用与输出

- 可引用输出仅 `BundleId`（桌面模板 ID），供 Desktops 的 `Properties.BundleId` 使用。最短片段（`<BundleLogicalId>` 为占位符，仅示意结构）：

```json
"BundleId": {"Fn::GetAtt": ["<BundleLogicalId>", "BundleId"]}
```

- ROS 依据该引用自动建立创建顺序（隐式依赖），无需额外 `DependsOn`。

## 易错边界

- 对 Bundle `Fn::GetAtt` 其他属性：官方输出只有 `BundleId`。
- 把 `UserDiskSizeGib` 写成整数或设置多块数据盘：schema 限定为最多 1 项的列表，勿与 `RootDiskSizeGib`（integer）混淆。
- 数据盘大小不大于镜像自带数据盘、普通镜像配 GPU 规格、GPU 镜像配非 GPU 规格：官方明确不支持。
- 对非图形型/高主频规格设置磁盘性能等级、对非系统镜像设置 `Language`：启用条件不满足。
- 套餐 ID 不要与工作区、策略组 ID 混用；后两者是 Desktops 的独立必填依赖。
- 模板结构正确不代表规格与镜像有库存；本页约束不构成对可购买性、账号权限或运行状况的验证。
