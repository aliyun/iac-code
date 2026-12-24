# 视频点播存储选型与适用场景

产品入口与核心选型见[视频点播 VOD](knowledge://clouds/aliyun/products/vod/vod.md)。本页只判断是否采用 VOD 存储，不展开 OSS 或视频直播资源的具体配置。

[官方产品概述](https://help.aliyun.com/zh/vod/product-overview/what-is-apsaravideo-vod)把视频点播定位为集音视频上传、媒体处理、媒资管理和分发播放于一体的一站式点播服务，并给出产品级分流：只需对象存储能力时直接使用对象存储 OSS；需要实时推流和观看时使用视频直播。选型先看业务形态，再决定是否编排 VOD 存储资源。

## 按场景选择

- **选择点播存储**：业务需要点播内容库——上传、转码等媒体处理、媒资管理、分发播放，并希望由点播统一处理与分发。确定使用点播且希望使用自有 OSS Bucket 时，ROS 侧用 `ALIYUN::VOD::Storage` 接入（[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-vod-storage)）；接入前提、`DefaultUpload` 与 ACL 风险见[接入专题](knowledge://clouds/aliyun/products/vod/vod-storage-onboarding.md)。
- **继续使用 OSS**：只需要对象存储能力，例如存放、读取或归档文件，没有点播处理、媒资管理和分发播放需求。此时媒资已经在 OSS 也不是接入点播的理由，继续按 OSS 资源管理，不要调用 VOD 存储资源（[什么是对象存储 OSS](https://help.aliyun.com/zh/oss/user-guide/what-is-oss)）。
- **选择视频直播**：核心需求是实时推流和观看。点播面向已上传和处理的内容库，实时直播场景不要通过接入 VOD 存储来实现（[视频直播](https://help.aliyun.com/zh/live/)）。
- **只读取已接入存储**：存储已经属于点播，模板只需要输出或引用 `GroupId`、`StorageUsage`、`StorageAcl` 等信息时，用只读的 `DATASOURCE::VOD::Storage`（[资源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-vod-storage)）。输入、依赖、刷新策略与返回属性见[查询专题](knowledge://clouds/aliyun/products/vod/vod-storage-query.md)。

## 点播系统 Bucket 与 OSS 自有 Bucket

确定使用点播后，存储有两种来源，只有自有 Bucket 才需要 `ALIYUN::VOD::Storage`（[存储管理](https://help.aliyun.com/zh/vod/user-guide/manage-vod-storage-media/)）：

- **点播系统 Bucket**：由点播托管，开通服务后默认未启用，需在控制台「媒资管理配置 > 存储管理」启用并完成系统授权，无需在 OSS 侧管理；存储与流出流量等成本更低，且不收取 CDN 回源流量费与 API 请求费。只用系统 Bucket 时模板不需要接入资源，读取存储信息仍按存储标识用数据源查询。
- **OSS 自有 Bucket**：媒资已在自有 Bucket 或需要 OSS 高级功能时选择，用 `ALIYUN::VOD::Storage` 接入；需点播与 OSS 双侧管理，费用按 OSS 计费，且直接在 OSS 端改动媒资易造成两侧信息不一致、引发播放失败，增删改建议统一通过点播进行。
- 两者可组合使用，同一地域可把其中一个设为默认上传地址，该地域上传的媒资落到默认地址；接入前提与默认上传行为见[接入专题](knowledge://clouds/aliyun/products/vod/vod-storage-onboarding.md)。

## 选型条件与接入前提

产品选型与 Bucket 接入前提回答两个不同问题，不能互相替代：

- **产品选型条件**：是否需要上传、转码、媒资管理、分发播放组成的点播内容库能力。结论为「否」时，即使 OSS Bucket 已存在、地域和存储类型也满足要求，也不应接入点播。
- **Bucket 接入前提**：确定选择点播后，`ALIYUN::VOD::Storage` 待接入的自有 Bucket 还须满足同地域、标准存储、未绑定 MPS 等条件；存量媒资需注册后才能转码、截图、获取播放地址（[存储管理](https://help.aliyun.com/zh/vod/user-guide/manage-vod-storage-media/)）。这些条件只说明「能不能添加」，不是「应不应该选点播」的依据；详细边界见接入专题。
- **已有 OSS 媒资的影响**：接入不会移动或修改 Bucket 中的现有文件。只有业务确实要点播统一处理和分发时，才进入接入流程；接入后存量媒资的处理要求见接入专题。

## 选型顺序

1. 先判断产品边界：对象存储、实时直播、点播内容库分别对应 OSS、视频直播、VOD。
2. 已确定使用 VOD 后，再判断存储是否已经接入：只读取已接入存储的信息，用 `DATASOURCE::VOD::Storage`；需要把已有 OSS 自有 Bucket 纳入点播统一处理与分发，用 `ALIYUN::VOD::Storage`。
3. 决定接入后，再核对 Bucket 前提：同地域、标准存储、未绑定 MPS、存量媒资注册等，见接入专题。
4. 本次若还涉及在线剪辑内容生产，再按[云剪辑工程产品选型与适用场景](knowledge://clouds/aliyun/products/vod/vod-editing-project-selection.md)判断是否由栈创建 `ALIYUN::VOD::EditingProject`；接入存储或需要转码分发本身不构成创建工程的理由。

## 容易踩的坑

- **把「媒资在 OSS」当成接入点播的充分条件**：是否接入取决于是否需要点播能力，而不是文件当前所在位置。
- **把实时观看误入点播**：实时推流和观看选择视频直播；不要为了直播需求添加 VOD 存储。
- **把接入前提当成产品选型条件**：同地域、标准存储、未绑定 MPS 只回答「这个 Bucket 能不能接入」，不回答「业务该不该选 VOD」。
- **只因要读取存储信息而新建接入资源**：查询已存在存储时用数据源即可；`DATASOURCE::VOD::Storage` 也不能创建存储或证明业务适合点播。
- **把 VOD 存储当通用 OSS 管理资源**：VOD 存储服务点播媒资链路，不新建 OSS Bucket；通用对象存储操作应使用 OSS 产品及其资源。
