// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import "@openzeppelin/contracts/token/ERC721/extensions/ERC721URIStorage.sol";

contract CoffeeTraceability is ERC721URIStorage {

    // ==========================================
    // STATUS KOPI
    // ==========================================

    enum Status {
        CREATED,
        HARVESTED,
        PROCESSED,
        IN_TRANSIT,
        WAREHOUSED,
        RETAIL,
        SOLD
    }


    // ==========================================
    // DATA BATCH KOPI
    // ==========================================

    struct CoffeeBatch {
        uint256 tokenId;
        string coffeeName;
        string origin;
        uint256 quantity;
        Status status;
        uint256 createdAt;
    }


    // ==========================================
    // RIWAYAT
    // ==========================================

    struct History {
        string action;
        address actor;
        uint256 timestamp;
    }


    // ==========================================
    // VARIABLE
    // ==========================================

    uint256 private nextTokenId = 1;

    // Token ID → Data Batch
    mapping(uint256 => CoffeeBatch) public batches;

    // Token ID → Riwayat
    mapping(uint256 => History[]) private histories;

    // Penerima yang dituju untuk pengiriman yang sedang berlangsung
    mapping(uint256 => address) public pendingReceiver;


    // ==========================================
    // EVENTS
    // ==========================================

    event BatchCreated(
        uint256 indexed tokenId,
        address indexed owner,
        string coffeeName
    );

    event StatusUpdated(
        uint256 indexed tokenId,
        Status oldStatus,
        Status newStatus,
        address indexed actor
    );

    event CustodyTransferred(
        uint256 indexed tokenId,
        address indexed previousOwner,
        address indexed newOwner
    );

    // Event khusus untuk alur konfirmasi dua pihak
    event CoffeeShipped(
        uint256 indexed tokenId,
        address indexed sender,
        address indexed receiver,
        uint256 timestamp
    );

    event CoffeeReceived(
        uint256 indexed tokenId,
        address indexed sender,
        address indexed receiver,
        uint256 timestamp
    );


    // ==========================================
    // CONSTRUCTOR
    // ==========================================

    constructor()
        ERC721("Coffee Traceability", "COFFEE")
    {}


    // ==========================================
    // 1. MINT NFT
    // ==========================================

    function mint(
        address to,
        uint256 tokenId,
        string memory metadataURI
    )
        internal
    {
        // Membuat NFT
        _safeMint(to, tokenId);

        // Menyimpan metadata NFT
        _setTokenURI(tokenId, metadataURI);
    }


    // ==========================================
    // 2. MEMBUAT BATCH KOPI
    // ==========================================

    function createBatch(
        string memory coffeeName,
        string memory origin,
        uint256 quantity,
        string memory metadataURI
    )
        public
        returns (uint256)
    {
        // Validasi nama kopi
        require(
            bytes(coffeeName).length > 0,
            "Nama kopi wajib diisi"
        );

        // Validasi asal kopi
        require(
            bytes(origin).length > 0,
            "Asal kopi wajib diisi"
        );

        // Validasi jumlah
        require(
            quantity > 0,
            "Jumlah harus lebih dari 0"
        );


        // ======================================
        // AMBIL TOKEN ID
        // ======================================

        uint256 tokenId = nextTokenId;


        // ======================================
        // MINT NFT
        // ======================================

        mint(
            msg.sender,
            tokenId,
            metadataURI
        );


        // ======================================
        // TOKEN ID BERIKUTNYA
        // ======================================

        nextTokenId++;


        // ======================================
        // SIMPAN DATA BATCH
        // ======================================

        batches[tokenId] = CoffeeBatch({
            tokenId: tokenId,
            coffeeName: coffeeName,
            origin: origin,
            quantity: quantity,
            status: Status.CREATED,
            createdAt: block.timestamp
        });


        // ======================================
        // SIMPAN HISTORY
        // ======================================

        histories[tokenId].push(
            History({
                action: "BATCH_CREATED",
                actor: msg.sender,
                timestamp: block.timestamp
            })
        );


        // ======================================
        // EVENT
        // ======================================

        emit BatchCreated(
            tokenId,
            msg.sender,
            coffeeName
        );


        return tokenId;
    }


    // ==========================================
    // 3. UPDATE STATUS
    // ==========================================

    function updateStatus(
        uint256 tokenId,
        Status newStatus
    )
        public
    {
        // Pastikan token ada
        require(
            _ownerOf(tokenId) != address(0),
            "Batch tidak ditemukan"
        );

        // Hanya pemilik NFT yang dapat
        // mengubah status
        require(
            ownerOf(tokenId) == msg.sender,
            "Hanya pemilik yang dapat mengubah status"
        );


        Status oldStatus =
            batches[tokenId].status;


        // Status IN_TRANSIT hanya dapat ditetapkan melalui shipCoffee()
        // Status WAREHOUSED hanya dapat ditetapkan melalui receiveCoffee()
        require(
            newStatus != Status.IN_TRANSIT,
            "Gunakan shipCoffee untuk memulai pengiriman"
        );

        require(
            newStatus != Status.WAREHOUSED,
            "Gunakan receiveCoffee untuk konfirmasi warehouse"
        );

        // ======================================
        // VALIDASI URUTAN STATUS
        // ======================================

        require(
            isValidTransition(
                oldStatus,
                newStatus
            ),
            "Perubahan status tidak valid"
        );


        // ======================================
        // UPDATE STATUS
        // ======================================

        batches[tokenId].status = newStatus;


        // ======================================
        // SIMPAN HISTORY
        // ======================================

        histories[tokenId].push(
            History({
                action: statusToString(newStatus),
                actor: msg.sender,
                timestamp: block.timestamp
            })
        );


        // ======================================
        // EVENT
        // ======================================

        emit StatusUpdated(
            tokenId,
            oldStatus,
            newStatus,
            msg.sender
        );
    }


    // ==========================================
    // 4. TRANSFER CUSTODY
    // ==========================================

    function transferCustody(
        uint256 tokenId,
        address newOwner
    )
        public
    {
        // Pastikan token ada
        require(
            _ownerOf(tokenId) != address(0),
            "Batch tidak ditemukan"
        );

        // Hanya pemilik yang dapat mentransfer
        require(
            ownerOf(tokenId) == msg.sender,
            "Hanya pemilik yang dapat mentransfer"
        );

        // Alamat tujuan tidak boleh kosong
        require(
            newOwner != address(0),
            "Alamat tujuan tidak valid"
        );

        // Batch yang siap dikirim harus melalui konfirmasi dua pihak.
        // Transfer custody generik tidak boleh melewati alur pengiriman.
        require(
            batches[tokenId].status != Status.PROCESSED &&
            batches[tokenId].status != Status.IN_TRANSIT,
            "Gunakan alur shipCoffee dan receiveCoffee"
        );

        address previousOwner =
            ownerOf(tokenId);


        // ======================================
        // TRANSFER NFT
        // ======================================

        _safeTransfer(
            previousOwner,
            newOwner,
            tokenId,
            ""
        );


        // ======================================
        // SIMPAN HISTORY
        // ======================================

        histories[tokenId].push(
            History({
                action: "CUSTODY_TRANSFERRED",
                actor: msg.sender,
                timestamp: block.timestamp
            })
        );


        // ======================================
        // EVENT
        // ======================================

        emit CustodyTransferred(
            tokenId,
            previousOwner,
            newOwner
        );
    }


    // ==========================================
    // 5. KONFIRMASI PENGIRIMAN (PENGIRIM)
    // ==========================================

    function shipCoffee(
        uint256 tokenId,
        address receiver
    )
        public
    {
        require(
            _ownerOf(tokenId) != address(0),
            "Batch tidak ditemukan"
        );

        require(
            ownerOf(tokenId) == msg.sender,
            "Hanya pemilik NFT yang dapat mengirim"
        );

        require(
            receiver != address(0) && receiver != msg.sender,
            "Alamat penerima tidak valid"
        );

        require(
            batches[tokenId].status == Status.PROCESSED,
            "Batch harus berstatus PROCESSED"
        );

        require(
            pendingReceiver[tokenId] == address(0),
            "Pengiriman sebelumnya belum selesai"
        );

        pendingReceiver[tokenId] = receiver;
        batches[tokenId].status = Status.IN_TRANSIT;

        histories[tokenId].push(
            History({
                action: "SHIPMENT_CONFIRMED_BY_SENDER",
                actor: msg.sender,
                timestamp: block.timestamp
            })
        );

        emit StatusUpdated(
            tokenId,
            Status.PROCESSED,
            Status.IN_TRANSIT,
            msg.sender
        );

        emit CoffeeShipped(
            tokenId,
            msg.sender,
            receiver,
            block.timestamp
        );
    }


    // ==========================================
    // 6. KONFIRMASI PENERIMAAN (PENERIMA)
    // ==========================================

    function receiveCoffee(
        uint256 tokenId
    )
        public
    {
        require(
            _ownerOf(tokenId) != address(0),
            "Batch tidak ditemukan"
        );

        address sender = ownerOf(tokenId);
        address expectedReceiver = pendingReceiver[tokenId];

        require(
            batches[tokenId].status == Status.IN_TRANSIT,
            "Batch tidak sedang dalam pengiriman"
        );

        require(
            expectedReceiver != address(0),
            "Penerima belum ditentukan"
        );

        require(
            msg.sender == expectedReceiver,
            "Hanya wallet penerima yang dituju"
        );

        // Efek status, perpindahan NFT, history, dan event terjadi
        // dalam satu transaksi. Jika transfer gagal, seluruh perubahan
        // otomatis di-revert oleh EVM.
        batches[tokenId].status = Status.WAREHOUSED;

        _safeTransfer(
            sender,
            expectedReceiver,
            tokenId,
            ""
        );

        delete pendingReceiver[tokenId];

        histories[tokenId].push(
            History({
                action: "WAREHOUSE_RECEIPT_CONFIRMED_BY_RECEIVER",
                actor: msg.sender,
                timestamp: block.timestamp
            })
        );

        emit StatusUpdated(
            tokenId,
            Status.IN_TRANSIT,
            Status.WAREHOUSED,
            msg.sender
        );

        emit CustodyTransferred(
            tokenId,
            sender,
            expectedReceiver
        );

        emit CoffeeReceived(
            tokenId,
            sender,
            expectedReceiver,
            block.timestamp
        );
    }


    // ==========================================
    // 7. MELIHAT DATA BATCH
    // ==========================================

    function getBatch(
        uint256 tokenId
    )
        public
        view
        returns (CoffeeBatch memory)
    {
        require(
            _ownerOf(tokenId) != address(0),
            "Batch tidak ditemukan"
        );

        return batches[tokenId];
    }


    // ==========================================
    // 6. MELIHAT PEMILIK NFT
    // ==========================================

    function getBatchOwner(
        uint256 tokenId
    )
        public
        view
        returns (address)
    {
        require(
            _ownerOf(tokenId) != address(0),
            "NFT tidak ditemukan"
        );

        return ownerOf(tokenId);
    }


    // ==========================================
    // 7. MELIHAT JUMLAH RIWAYAT
    // ==========================================

    function getHistoryCount(
        uint256 tokenId
    )
        public
        view
        returns (uint256)
    {
        require(
            _ownerOf(tokenId) != address(0),
            "Batch tidak ditemukan"
        );

        return histories[tokenId].length;
    }


    // ==========================================
    // 8. MELIHAT RIWAYAT
    // ==========================================

    function getHistory(
        uint256 tokenId,
        uint256 index
    )
        public
        view
        returns (
            string memory action,
            address actor,
            uint256 timestamp
        )
    {
        require(
            _ownerOf(tokenId) != address(0),
            "Batch tidak ditemukan"
        );

        require(
            index < histories[tokenId].length,
            "Index history tidak valid"
        );


        History memory history =
            histories[tokenId][index];


        return (
            history.action,
            history.actor,
            history.timestamp
        );
    }


    // ==========================================
    // 9. VALIDASI PERUBAHAN STATUS
    // ==========================================

    function isValidTransition(
        Status oldStatus,
        Status newStatus
    )
        public
        pure
        returns (bool)
    {
        if (
            oldStatus == Status.CREATED &&
            newStatus == Status.HARVESTED
        ) {
            return true;
        }

        if (
            oldStatus == Status.HARVESTED &&
            newStatus == Status.PROCESSED
        ) {
            return true;
        }

        if (
            oldStatus == Status.PROCESSED &&
            newStatus == Status.IN_TRANSIT
        ) {
            return true;
        }

        if (
            oldStatus == Status.IN_TRANSIT &&
            newStatus == Status.WAREHOUSED
        ) {
            return true;
        }

        if (
            oldStatus == Status.WAREHOUSED &&
            newStatus == Status.RETAIL
        ) {
            return true;
        }

        if (
            oldStatus == Status.RETAIL &&
            newStatus == Status.SOLD
        ) {
            return true;
        }

        return false;
    }


    // ==========================================
    // 10. KONVERSI STATUS KE STRING
    // ==========================================

    function statusToString(
        Status status
    )
        internal
        pure
        returns (string memory)
    {
        if (status == Status.CREATED) {
            return "CREATED";
        }

        if (status == Status.HARVESTED) {
            return "HARVESTED";
        }

        if (status == Status.PROCESSED) {
            return "PROCESSED";
        }

        if (status == Status.IN_TRANSIT) {
            return "IN_TRANSIT";
        }

        if (status == Status.WAREHOUSED) {
            return "WAREHOUSED";
        }

        if (status == Status.RETAIL) {
            return "RETAIL";
        }

        if (status == Status.SOLD) {
            return "SOLD";
        }

        return "UNKNOWN";
    }


    // ==========================================
    // 11. JUMLAH NFT YANG DIMILIKI
    // ==========================================

    function getMyCoffeeCount()
        public
        view
        returns (uint256)
    {
        return balanceOf(msg.sender);
    }


    // ==========================================
    // 12. NFT METADATA
    // ==========================================

    function getTokenURI(
        uint256 tokenId
    )
        public
        view
        returns (string memory)
    {
        require(
            _ownerOf(tokenId) != address(0),
            "NFT tidak ditemukan"
        );

        return tokenURI(tokenId);
    }


    // ==========================================
    // REQUIRED OPENZEPPELIN OVERRIDE
    // ==========================================

    function supportsInterface(
        bytes4 interfaceId
    )
        public
        view
        override(ERC721URIStorage)
        returns (bool)
    {
        return super.supportsInterface(interfaceId);
    }
}